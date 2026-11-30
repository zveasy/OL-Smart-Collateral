from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
import json
import os
import subprocess
import sys
import unittest
from integrations.omnis_capital.auth import Authority,Grant
from integrations.omnis_capital.exporter import Exporter
from integrations.omnis_capital.contracts import digest
from liquidity_intelligence.asset_registry import AssetRecord,AssetClass
from liquidity_intelligence.service import LiquidityIntelligenceService
TODAY=date(2026,11,29)
FIXTURE=Path(__file__).parent/'fixtures/omnis_capital/equipment.json'

def setup_fixture():
    temp=TemporaryDirectory()
    service=LiquidityIntelligenceService(store_path=Path(temp.name)/'events.jsonl')
    summary=json.loads(FIXTURE.read_text())
    service.assets.register('synthetic-operator',AssetRecord(asset_id='synthetic-robot-001',asset_class=AssetClass.EQUIPMENT,ownership_percentage=100,current_valuation='1000000.00',evidence_references=['synthetic-valuation']))
    service.assets.update_valuation('synthetic-operator','synthetic-robot-001','2026-11-29',Decimal('1000000.00'),source='synthetic-valuation')
    auth=Authority()
    token=auth.issue(Grant('synthetic-reader','synthetic-operator',frozenset({'synthetic-robot-001'}),date(2027,1,1),'synthetic-consent'))
    exporter=Exporter(service.assets,auth,{('synthetic-operator','synthetic-robot-001'):summary})
    return temp,service,summary,auth,token,exporter

def emit(exporter,token,**kwargs):
    args={'today':TODAY,'terms_hash':'a'*64,'report_id':'synthetic-report','transaction_id':'synthetic-transaction'}
    args.update(kwargs)
    return exporter.export(token,'synthetic-operator','synthetic-robot-001',**args)

class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp,self.service,self.summary,self.auth,self.token,self.exporter=setup_fixture()
    def tearDown(self):self.temp.cleanup()
    def test_export_is_deterministic_pure_and_unverified(self):
        before=self.service.audit_bundle('synthetic-operator')
        first=emit(self.exporter,self.token)
        self.assertEqual(first,emit(self.exporter,self.token))
        self.assertEqual(before,self.service.audit_bundle('synthetic-operator'))
        self.assertEqual(first['valuation']['payload']['valuation'],'1000000.00')
        self.assertEqual(first['valuation']['evidence_status'],'UNVERIFIED')
        self.assertEqual(first['manifest']['commercial_status'],'HOLD')
        self.assertFalse(first['manifest']['source_owner_accepted'])
    def test_legacy_get_read_routes_do_not_append_events(self):
        from api_layer.rest_api.liquidity_routes import collateral_health,borrowing_capacity
        before=self.service.audit_bundle('synthetic-operator')
        collateral_health('synthetic-robot-001',tenant='synthetic-operator',service=self.service)
        borrowing_capacity('synthetic-robot-001',tenant='synthetic-operator',service=self.service)
        self.assertEqual(before,self.service.audit_bundle('synthetic-operator'))
        self.service.record_collateral_report('synthetic-operator','synthetic-robot-001')
        self.assertNotEqual(before,self.service.audit_bundle('synthetic-operator'))
    def test_missing_and_tampered_evidence_fail_closed(self):
        for key,value in [('evidence_status','VERIFIED'),('evidence_status','DISPUTED'),('synthetic',False),('insurance_expires_on','2020-01-01'),('observed_on','2030-01-01'),('recovery_cost','NaN'),('estimated_resale_value','1000001'),('useful_life_months',True),('operating_hours','100'),('owner_id','synthetic-other'),('lien_priority',2),('maintenance_current',False),('insurance_limit','1'),('source_hash','bad')]:
            with self.subTest(key=key,value=value):
                s=deepcopy(self.summary);s[key]=value
                exp=Exporter(self.service.assets,self.auth,{('synthetic-operator','synthetic-robot-001'):s})
                with self.assertRaises(ValueError):emit(exp,self.token)
        exp=Exporter(self.service.assets,self.auth,{})
        with self.assertRaises(ValueError):emit(exp,self.token)
    def test_exact_fields_and_decimal_types(self):
        for value in ['Infinity','-1','1e3',True,1.2,'1.001']:
            with self.subTest(value=value):
                s=deepcopy(self.summary);s['recovery_cost']=value
                exp=Exporter(self.service.assets,self.auth,{('synthetic-operator','synthetic-robot-001'):s})
                with self.assertRaises(ValueError):emit(exp,self.token)
        s=deepcopy(self.summary);s['verified']=True
        exp=Exporter(self.service.assets,self.auth,{('synthetic-operator','synthetic-robot-001'):s})
        with self.assertRaises(ValueError):emit(exp,self.token)
    def test_conflicting_report_replay_rejects_but_new_report_is_allowed(self):
        emit(self.exporter,self.token)
        self.service.assets.update_valuation('synthetic-operator','synthetic-robot-001','2026-11-29',Decimal('900000.00'),source='synthetic-valuation')
        with self.assertRaises(ValueError):emit(self.exporter,self.token)
        new=emit(self.exporter,self.token,report_id='synthetic-new-report')
        self.assertEqual(new['valuation']['payload']['valuation'],'900000.00')
    def test_valuation_date_and_source_cannot_be_relabelled(self):
        for observed,source in [('2035-01-01','synthetic-valuation'),('2020-01-01','synthetic-valuation'),('2026-11-29','owner'),('2026-11-29','synthetic-unreferenced')]:
            with self.subTest(observed=observed,source=source):
                self.service.assets.update_valuation('synthetic-operator','synthetic-robot-001',observed,Decimal('2000000.00'),source=source)
                with self.assertRaises(ValueError):emit(self.exporter,self.token)
        self.service.assets.update_valuation('synthetic-operator','synthetic-robot-001','2026-11-29',Decimal('1000000.00'),source='synthetic-valuation')
        self.assertEqual(emit(self.exporter,self.token)['valuation']['payload']['valuation'],'1000000.00')
    def test_missing_valuation_observation_rejects(self):
        asset=self.service.assets.get('synthetic-operator','synthetic-robot-001')
        from unittest.mock import patch
        with patch.object(self.service.assets,'get',return_value=asset.model_copy(update={'historical_valuations':[]})):
            with self.assertRaises(ValueError):emit(self.exporter,self.token)
    def test_source_hash_tamper_rejected(self):
        self.exporter.summaries[('synthetic-operator','synthetic-robot-001')]['operating_hours']=1001
        with self.assertRaises(ValueError):emit(self.exporter,self.token)
    def test_duplicate_serial_rejected(self):
        self.exporter.summaries[('synthetic-other','synthetic-other-asset')]=deepcopy(self.summary)
        with self.assertRaises(ValueError):emit(self.exporter,self.token)
    def test_consumer_compatibility_if_pinned_checkout_supplied(self):
        root=os.environ.get('OMNIS_CAPITAL_CHECKOUT')
        if not root:self.skipTest('Set OMNIS_CAPITAL_CHECKOUT for independent compatibility')
        head=subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()
        self.assertEqual(head,'827b4957ea9ff5ea3d88566600d1afa7a8ef1e4b')
        sys.path.insert(0,str(Path(root)/'src'))
        from omnis_capital.governance_store import GovernanceStore
        from omnis_capital.integrations_v2 import read_report
        from omnis_capital.pilot_adapters import validate_partner_packet
        bundle=emit(self.exporter,self.token)
        store=GovernanceStore()
        try:
            admin=store.bootstrap_admin('synthetic-admin',date(2027,1,1))
            token=store.create_actor(admin,'synthetic-reader',['viewer'],['synthetic-operator'],date(2027,1,1),today=TODAY)
            v2=read_report(bundle['valuation'],store,token,today=TODAY)
            v1=validate_partner_packet(bundle['equipment_summary'],store,token,today=TODAY)
            self.assertEqual(v2['commercial_status'],'HOLD');self.assertFalse(v1['operational_authority'])
            self.assertEqual(v1['payload']['monitoring']['estimated_net_recovery'],Decimal('90000.00'))
        finally:store.close()
