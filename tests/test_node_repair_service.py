import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import node_repair_service as m

class NodeRepairTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
        (self.root/'projects').mkdir();(self.root/'contracts').mkdir()
        self.target=self.root.parent/(self.root.name+'-target');self.target.mkdir();self.addCleanup(lambda:__import__('shutil').rmtree(self.target))
        self.contract=self.root/'contracts/node.json';m.save(self.contract,{'production_apply_authorized':False})
        self.policy=self.root/'projects/node.json';m.save(self.policy,{'enabled':True,'authorization_reference':'test owner','target':str(self.target),'contract':'contracts/node.json','total_seconds':60,'command':['fixed-worker','{request}','{output}']})
        self.addCleanup(patch.stopall);patch.object(m,'ROOT',self.root).start();patch.object(m,'manifest',return_value={'digest':'code'}).start()
        self.service=m.NodeRepairs(self.policy);self.key='a'*64
    def test_actual_dispatch_once_and_immutable_allowance(self):
        record,dup=self.service.accept({'requestId':self.key});calls=[]
        def worker(argv,out,timeout):
            calls.append(argv);m.save(Path(argv[2]),{'requestId':self.key,'status':'awaiting_owner_review','productionApplyAuthorized':False,'after':{'label':'candidate'}});return 0
        with patch.object(self.service,'dispatch',side_effect=worker):
            result=self.service.process(self.key);self.service.process(self.key)
        again,dup=self.service.accept({'requestId':self.key})
        self.assertEqual(len(calls),1);self.assertTrue(dup);self.assertEqual(again['deadline'],record['deadline']);self.assertEqual(result['status'],'awaiting_owner_review')
    def test_deadline_and_interrupt_never_restart(self):
        r,_=self.service.accept({'requestId':self.key});r['deadline']=0;m.save(self.service.path(self.key),r)
        with patch.object(self.service,'dispatch') as worker:self.assertEqual(self.service.process(self.key)['status'],'decision_required');worker.assert_not_called()
        r['status']='running';m.save(self.service.path(self.key),r);self.service.recover()
        self.assertEqual(self.service.get(self.key)['status'],'decision_required')
    def test_notes_cannot_supply_commands_and_authority_changes_block(self):
        with self.assertRaises(ValueError):self.service.accept({'requestId':self.key,'command':['evil']})
        self.contract.write_text('{}')
        with self.assertRaises(ValueError):self.service.accept({'requestId':self.key})
    def test_http_origin_token_status_and_queue(self):
        server=m.make_server(self.service,0);threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        origin='http://127.0.0.1:'+str(server.server_port)
        def request(method,path,data=None,headers=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port);h={'Origin':origin,'X-Review-Token':self.service.token,'Content-Type':'application/json'};h.update(headers or {})
            c.request(method,path,json.dumps(data) if data is not None else None,h);r=c.getresponse();value=json.loads(r.read());c.close();return r.status,value
        self.assertEqual(request('POST','/api/requests',{'requestId':self.key},{'Origin':'http://evil'})[0],403)
        self.assertEqual(request('POST','/api/requests',{'requestId':self.key},{'X-Review-Token':'bad'})[0],403)
        self.assertEqual(request('POST','/api/requests',{'requestId':self.key})[0],202)
        self.assertEqual(request('GET','/api/requests/'+self.key)[1]['status'],'queued')
        self.assertEqual(request('GET','/api/requests/../bad')[0],409)
    def test_wrong_candidate_identity_is_not_success(self):
        self.service.accept({'requestId':self.key})
        def worker(argv,*args):m.save(Path(argv[2]),{'requestId':'wrong','status':'awaiting_owner_review','productionApplyAuthorized':False});return 0
        with patch.object(self.service,'dispatch',side_effect=worker):result=self.service.process(self.key)
        self.assertEqual(result['status'],'decision_required')

    def test_clock_rollback_and_monotonic_exhaustion_do_not_extend_budget(self):
        r,_=self.service.accept({'requestId':self.key})
        with patch.object(m.time,'time',return_value=r['created_at']-10),patch.object(self.service,'dispatch') as worker:
            self.assertEqual(self.service.process(self.key)['status'],'decision_required');worker.assert_not_called()
        r['status']='queued';r['deadline_monotonic']=0;m.save(self.service.path(self.key),r)
        with patch.object(self.service,'dispatch') as worker:
            self.assertEqual(self.service.process(self.key)['status'],'decision_required');worker.assert_not_called()

    def test_missing_watchdog_proof_blocks_recovery(self):
        r,_=self.service.accept({'requestId':self.key});r['status']='running';m.save(self.service.path(self.key),r)
        out=self.service.queue/self.key;out.mkdir();m.save(out/'command.json',['worker'])
        with self.assertRaisesRegex(ValueError,'termination unverified'):self.service.recover()

    def test_nonzero_worker_exit_cannot_publish_an_otherwise_valid_candidate(self):
        self.service.accept({'requestId':self.key})
        def worker(argv,*args):
            m.save(Path(argv[2]),{'requestId':self.key,'status':'awaiting_owner_review','productionApplyAuthorized':False})
            return 2
        with patch.object(self.service,'dispatch',side_effect=worker):result=self.service.process(self.key)
        self.assertEqual(result['status'],'decision_required')
        self.assertNotIn('result',result)
