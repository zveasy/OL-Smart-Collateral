import json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from integrations.omnis_capital.lifecycle import run_lifecycle
from integrations.omnis_capital.lifecycle_contracts import context
F=Path(__file__).parent/'fixtures/omnis_capital/unified-case-v1.json'
class LifecycleTests(unittest.TestCase):
    def setUp(self):self.m=json.loads(F.read_text());self.c={k:v for k,v in self.m.items() if k!='terms'}
    def test_actual_source_and_reservation(self):
        with TemporaryDirectory() as d:
            r=run_lifecycle(self.m,d,lambda c,f:f(),source_revision='a'*40)
            self.assertEqual(r['payload']['valuation']['entity_id'],self.c['operator_id'])
            self.assertEqual(r['reservation']['context'],self.c)
            self.assertEqual(r['payload']['equipment_summary']['transaction_id'],self.c['transaction_id'])
    def test_all_identity_substitutions_rejected(self):
        for key in ('case_id','borrower_id','manufacturer_id','operator_id','equipment_asset_id','financing_application_id','transaction_id','terms_hash','terms_version','lender_id','consent_version'):
            bad=dict(self.c);bad[key]='other'
            with self.subTest(key=key),self.assertRaises((ValueError,PermissionError)):context(bad,self.c)
    def test_non_synthetic_or_missing_evidence_rejected(self):
        for key,value in [('synthetic',False),('evidence_status','VERIFIED'),('evidence_version',True),('source_owner_acceptance','ACCEPTED')]:
            with self.subTest(key=key),self.assertRaises(ValueError):context(dict(self.c,**{key:value}),self.c)
    def test_barrier_denial_prevents_source(self):
        def deny(c,f):raise PermissionError('Revoked')
        with TemporaryDirectory() as d,self.assertRaises(PermissionError):run_lifecycle(self.m,d,deny,source_revision='a'*40)

    def test_extra_fields_on_both_sides_rejected(self):
        extra=dict(self.c,unapproved='claim')
        with self.assertRaises(ValueError):context(extra,extra)
    def test_invalid_registered_context_rejected(self):
        for key,value in [('correlation_id',''),('correlation_id','☃'),('correlation_id','x'*129),('lender_id',True),('event_sequence',True),('evidence_version',0),('consent_version',1.5),('terms_version',9007199254740992),('terms_hash',123),('synthetic',1)]:
            bad=dict(self.c,**{key:value})
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):context(bad,bad)
    def test_unregistered_version_or_correlation_change_rejected(self):
        for key,value in [('correlation_id','synthetic-other'),('event_sequence',2),('evidence_version',2)]:
            with self.subTest(key=key),self.assertRaises(PermissionError):context(dict(self.c,**{key:value}),self.c)
