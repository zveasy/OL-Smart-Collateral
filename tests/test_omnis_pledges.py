import json,unittest,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from integrations.omnis_capital.pledge_store import PledgeStore
class PledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.path=Path(self.tmp.name)/'pledges.db';m=json.loads((Path(__file__).parent/'fixtures/omnis_capital/unified-case-v1.json').read_text());self.c={k:v for k,v in m.items() if k!='terms'}
        self.auth=lambda a,op,c:a=='owner';self.s=PledgeStore(self.path,self.auth)
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def reserve(self,s=None,ctx=None,rid='synthetic-pledge'):
        return (s or self.s).reserve(ctx or self.c,serial_number='SYNTHETIC-ASSET',reservation_id=rid,actor='owner')
    def test_identical_retry_once(self):
        self.assertEqual(self.reserve(),self.reserve());self.assertEqual(len(self.s.history()),1)
    def test_restart_and_second_connection_conflict(self):
        self.reserve();other=PledgeStore(self.path,self.auth)
        try:
            with self.assertRaises(sqlite3.IntegrityError):self.reserve(other,rid='synthetic-second')
        finally:other.close()
    def test_asset_alias_rejected(self):
        self.reserve();c=dict(self.c,equipment_asset_id='synthetic-alias')
        with self.assertRaises(sqlite3.IntegrityError):self.reserve(ctx=c,rid='synthetic-second')
    def test_changed_retry_and_wrong_actor(self):
        self.reserve()
        with self.assertRaises(ValueError):self.reserve(ctx=dict(self.c,transaction_id='synthetic-other'))
        with self.assertRaises(PermissionError):self.s.release('synthetic-pledge',actor='other')
        self.assertFalse(self.s.history()[0]['released'])
    def test_release_retains_history(self):
        self.reserve();self.s.release('synthetic-pledge',actor='owner');self.reserve(rid='synthetic-next')
        self.assertEqual([r['released'] for r in self.s.history()],[True,False])

    def test_tampered_persisted_receipt_rejected_on_all_paths(self):
        self.reserve()
        body=json.loads(self.s.db.execute('SELECT body FROM reservations').fetchone()[0]);body['context']['transaction_id']='synthetic-tampered'
        self.s.db.execute('UPDATE reservations SET body=?',(json.dumps(body),))
        for action in (self.s.history,self.reserve,lambda:self.s.release('synthetic-pledge',actor='owner')):
            with self.assertRaises(ValueError):action()
    def test_tampered_identity_column_rejected(self):
        self.reserve();self.s.db.execute("UPDATE reservations SET asset='synthetic-other'")
        with self.assertRaises(ValueError):self.s.history()
