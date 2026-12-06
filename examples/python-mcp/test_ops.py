import json
from pathlib import Path
import subprocess
import sys
import unittest
from ops import connect, receive, materialize, transfer, transition, deliver_mock, seed, report, NOW

class OperationsTests(unittest.TestCase):
    def setUp(self): self.db=connect()
    def tearDown(self): self.db.close()
    def ticket(self,category='billing',uncertain=False):
        receive(self.db,'REQ-0001',category,uncertain=uncertain)
        materialize(self.db,'REQ-0001')
    def test_duplicate_intake_is_idempotent(self):
        self.assertTrue(receive(self.db,'REQ-0001','billing'))
        self.assertFalse(receive(self.db,'REQ-0001','billing'))
        self.assertEqual(report(self.db)['counts']['intake'],1)
    def test_same_id_different_payload_rejected(self):
        receive(self.db,'REQ-0001','billing')
        with self.assertRaises(ValueError): receive(self.db,'REQ-0001','technical')
    def test_invalid_id_rejected(self):
        with self.assertRaises(ValueError): receive(self.db,"'; DROP TABLE tickets;--",'billing')
    def test_routing_and_channel(self):
        self.ticket('technical')
        self.assertEqual(self.db.execute('SELECT owner FROM tickets').fetchone()[0],'agent-b')
        self.assertEqual(self.db.execute('SELECT channel FROM outbox').fetchone()[0],'teams')
    def test_uncertain_request_is_preserved_for_review(self):
        self.ticket('billing',True)
        self.assertEqual(report(self.db)['unassigned'][0]['state'],'review')
        self.assertEqual(report(self.db)['counts']['intake'],1)
    def test_retry_does_not_duplicate_ticket_or_notification(self):
        self.ticket()
        self.assertFalse(materialize(self.db,'REQ-0001'))
        self.assertEqual(report(self.db)['counts']['outbox'],1)
    def test_transfer_records_actor_and_before_after(self):
        self.ticket(); transfer(self.db,'REQ-0001','agent-a','agent-b',1)
        row=self.db.execute("SELECT * FROM audit WHERE action='transfer'").fetchone()
        self.assertEqual((row['actor'],row['before_value'],row['after_value']),('agent-a','agent-a','agent-b'))
    def test_unauthorized_transfer_rejected(self):
        self.ticket()
        with self.assertRaises(PermissionError): transfer(self.db,'REQ-0001','outsider','agent-b',1)
        self.assertEqual(report(self.db)['counts']['audit'],1)
    def test_stale_update_is_rejected_without_new_notification(self):
        self.ticket(); transfer(self.db,'REQ-0001','agent-a','agent-b',1)
        with self.assertRaises(ValueError): transfer(self.db,'REQ-0001','supervisor','agent-a',1)
        self.assertEqual(report(self.db)['counts']['outbox'],2)
    def test_outbox_failure_rolls_back_transfer(self):
        self.ticket()
        self.db.execute("CREATE TRIGGER fail_outbox BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT,'simulated failure'); END;")
        with self.assertRaises(Exception): transfer(self.db,'REQ-0001','agent-a','agent-b',1)
        row=self.db.execute('SELECT owner,version FROM tickets').fetchone()
        self.assertEqual(tuple(row),('agent-a',1))
        self.assertEqual(report(self.db)['counts']['audit'],1)
    def test_failure_keeps_ticket_and_retries(self):
        self.ticket(); deliver_mock(self.db,'email')
        self.assertEqual(report(self.db)['counts']['tickets'],1)
        self.assertEqual(report(self.db)['failures'][0]['state'],'failed')
        deliver_mock(self.db)
        self.assertEqual(report(self.db)['failures'],[])
        self.assertEqual(deliver_mock(self.db),0)
    def test_retry_limit_is_visible_not_silent(self):
        self.ticket()
        for _ in range(5): deliver_mock(self.db,'email')
        row=self.db.execute('SELECT state,attempts FROM outbox').fetchone()
        self.assertEqual(tuple(row),('failed',3))
    def test_invalid_state_jump_rejected(self):
        self.ticket()
        with self.assertRaises(ValueError): transition(self.db,'REQ-0001','agent-a','done',1)
    def test_completed_tickets_not_delayed(self):
        seed(self.db)
        self.assertEqual([r['id'] for r in report(self.db)['delayed']],['REQ-0001','REQ-0003'])
    def test_reconciliation_and_grace(self):
        receive(self.db,'REQ-0001','billing',NOW-899)
        self.assertEqual(report(self.db)['missing'],[])
        self.assertEqual(report(self.db,NOW+1)['missing'][0]['id'],'REQ-0001')
    def test_fixture_expected_ids_and_counts(self):
        seed(self.db); r=report(self.db)
        self.assertEqual([x['id'] for x in r['missing']],['REQ-0004'])
        self.assertEqual([x['id'] for x in r['unassigned']],['REQ-0003','REQ-0006'])
        self.assertEqual(r['counts']['intake'],6)
        self.assertEqual(r['counts']['tickets'],5)
    def test_empty_dataset(self):
        r=report(self.db)
        self.assertTrue(all(not r[k] for k in ('missing','unassigned','delayed','failures')))

class MCPTests(unittest.TestCase):
    def call(self,messages):
        p=subprocess.run([sys.executable,str(Path(__file__).with_name('mcp_server.py'))],input='\n'.join(json.dumps(m) for m in messages)+'\n',text=True,capture_output=True,encoding='utf-8',timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        return [json.loads(s) for s in p.stdout.splitlines()]
    def start(self):
        return [{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test-client','version':'1'}}}, {'jsonrpc':'2.0','method':'notifications/initialized'}]
    def test_real_stdio_tool_roundtrip(self):
        output=self.call(self.start()+[{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'get_operations_health','arguments':{}}}])
        self.assertEqual(output[1]['result']['tools'][0]['name'],'get_operations_health')
        data=json.loads(output[2]['result']['content'][0]['text'])
        self.assertEqual(data['missing'][0]['id'],'REQ-0004')
    def test_unknown_tool_rejected(self):
        out=self.call(self.start()+[{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'delete_all'}}])
        self.assertIn('error',out[-1])
    def test_sql_and_file_arguments_not_accepted(self):
        for args in ({'sql':'DELETE FROM tickets'},{'path':'/etc/passwd'}):
            out=self.call(self.start()+[{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'get_operations_health','arguments':args}}])
            self.assertIn('error',out[-1])
    def test_initialize_required(self):
        out=self.call([{'jsonrpc':'2.0','id':1,'method':'tools/list'}])
        self.assertIn('error',out[0])

if __name__=='__main__': unittest.main(verbosity=2)
