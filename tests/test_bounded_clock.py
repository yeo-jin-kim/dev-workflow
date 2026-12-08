"""Real file-lock contention must consume, never renew, an existing allowance."""
import fcntl,json,os,sys,tempfile,threading,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import bounded_clock as clock

class ClockContention(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.mark=Path(self.temp.name)/'clock.json';self.fd=os.open(self.mark.with_suffix('.lock'),os.O_CREAT|os.O_RDWR,0o600);self.addCleanup(os.close,self.fd)
        self.wall,self.mono=time.time(),time.monotonic()
    def call(self,seconds=10):return clock.remaining(self.wall,self.mono,self.wall+seconds,self.mono+seconds,self.mark)
    def test_short_contention_waits_and_charges_elapsed_time(self):
        fcntl.flock(self.fd,fcntl.LOCK_EX);result=[];errors=[]
        def invoke():
            try:result.append(self.call())
            except Exception as error:errors.append(error)
        thread=threading.Thread(target=invoke);thread.start();time.sleep(.06);fcntl.flock(self.fd,fcntl.LOCK_UN);thread.join(2)
        self.assertFalse(thread.is_alive());self.assertEqual(errors,[]);self.assertEqual(len(result),1);self.assertLess(result[0],9.96)
        self.assertEqual(json.loads(self.mark.read_text())['remaining'],result[0])
    def test_busy_writer_does_not_wait_indefinitely_or_create_allowance(self):
        fcntl.flock(self.fd,fcntl.LOCK_EX);start=time.monotonic()
        with self.assertRaises(BlockingIOError):self.call()
        self.assertLess(time.monotonic()-start,2);self.assertFalse(self.mark.exists())
    def test_expiry_during_contention_is_not_replenished(self):
        fcntl.flock(self.fd,fcntl.LOCK_EX);errors=[]
        def invoke():
            try:self.call(.02)
            except Exception as error:errors.append(error)
        thread=threading.Thread(target=invoke);thread.start();time.sleep(.06);fcntl.flock(self.fd,fcntl.LOCK_UN);thread.join(2)
        self.assertFalse(thread.is_alive());self.assertEqual(len(errors),1);self.assertIsInstance(errors[0],TimeoutError)
        self.assertLessEqual(json.loads(self.mark.read_text())['remaining'],0)
    def test_guarded_write_failure_is_not_retried(self):
        with patch.object(clock,'save',side_effect=BlockingIOError('write failed')) as writer:
            with self.assertRaises(BlockingIOError):self.call()
        self.assertEqual(writer.call_count,1)

    def test_late_successful_acquisition_does_not_enter_guarded_body(self):
        from contextlib import contextmanager
        released=[]
        @contextmanager
        def delayed(path):
            try:
                time.sleep(1.02);yield
            finally:released.append(True)
        with patch.object(clock,'lock',side_effect=delayed),patch.object(clock,'save') as writer:
            with self.assertRaises(BlockingIOError):self.call()
        self.assertEqual(released,[True]);writer.assert_not_called();self.assertFalse(self.mark.exists())
