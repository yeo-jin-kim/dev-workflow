import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import desktop_notifications as d
class DesktopNotices(unittest.TestCase):
    def test_os_delivery_is_opt_in_scoped_and_not_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();folder=root/'.local/notifications';folder.mkdir(parents=True)
            event={'id':'a'*64,'identity':'approved','status':'completed','at':100,'private':'DO NOT SEND THIS'};(folder/'event.json').write_text(json.dumps(event))
            with patch.object(d.jobs,'ROOT',root),patch.object(d.sys,'platform','darwin'),patch.object(d.subprocess,'run',return_value=type('Result',(),{'returncode':0})()) as send:
                self.assertEqual(d.flush({'other'},0)['attempted'],0)
                self.assertEqual(d.flush({'approved'},101)['attempted'],0)
                self.assertEqual(d.flush({'approved'},0)['attempted'],1)
                self.assertEqual(d.flush({'approved'},0)['attempted'],0)
                self.assertNotIn('DO NOT SEND THIS',str(send.call_args))
                self.assertEqual(send.call_count,1)
    def test_ambiguous_attempt_is_not_sent_again(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();(root/'.local/notifications').mkdir(parents=True);(root/'.local/desktop-notifications').mkdir()
            (root/'.local/notifications/event.json').write_text(json.dumps({'id':'a'*64,'identity':'approved','status':'completed','at':100}))
            (root/'.local/desktop-notifications'/('a'*64+'.attempt.json')).write_text('{}')
            with patch.object(d.jobs,'ROOT',root),patch.object(d.sys,'platform','darwin'),patch.object(d.subprocess,'run',side_effect=AssertionError('No duplicate OS notice')):
                self.assertEqual(d.flush({'approved'},0)['attempted'],0)
