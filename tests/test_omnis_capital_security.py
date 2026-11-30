from dataclasses import replace
from datetime import date
import json
import unittest
from integrations.omnis_capital.auth import Grant
from integrations.omnis_capital.app import ReadOnlyApp
from test_omnis_capital_export import setup_fixture,emit,TODAY

class SecurityTests(unittest.TestCase):
    def setUp(self):self.temp,self.service,self.summary,self.auth,self.token,self.exporter=setup_fixture()
    def tearDown(self):self.temp.cleanup()
    def test_missing_cross_tenant_and_scope_denied(self):
        before=self.service.audit_bundle('synthetic-operator')
        base=Grant('synthetic-reader','synthetic-operator',frozenset({'synthetic-robot-001'}),date(2027,1,1),'synthetic-consent')
        grants=[replace(base,tenant='synthetic-other'),replace(base,asset_ids=frozenset({'synthetic-other'})),replace(base,scope='admin'),replace(base,audience='another'),replace(base,purpose='trading'),replace(base,expires_on=date(2026,1,1))]
        for token in ['',None,'forged']+[self.auth.issue(g) for g in grants]:
            with self.subTest(token=bool(token)):
                with self.assertRaises(PermissionError):emit(self.exporter,token)
        self.assertEqual(before,self.service.audit_bundle('synthetic-operator'))
    def test_revocation_propagates_on_every_read(self):
        emit(self.exporter,self.token)
        self.auth.revoke_consent('synthetic-consent')
        with self.assertRaises(PermissionError):emit(self.exporter,self.token)
    def test_credential_revocation(self):
        self.auth.revoke(self.token)
        with self.assertRaises(PermissionError):emit(self.exporter,self.token)
    def test_wsgi_read_scope_disabled_default_and_no_cache(self):
        env={'REQUEST_METHOD':'GET','PATH_INFO':'/synthetic/collateral','REMOTE_ADDR':'127.0.0.1','QUERY_STRING':'asset_id=synthetic-robot-001&report_id=synthetic-report&transaction_id=synthetic-transaction','HTTP_AUTHORIZATION':'Bearer '+self.token,'HTTP_X_TENANT_ID':'synthetic-operator'}
        app=ReadOnlyApp(self.exporter,today=lambda:TODAY,terms_hash='a'*64)
        def request(e):
            response=[]
            body=b''.join(app(e,lambda status,headers:response.extend([status,dict(headers)])))
            return response,json.loads(body)
        self.assertTrue(request(env)[0][0].startswith('403'))
        app.enabled=True
        response,body=request(env)
        self.assertEqual(response[0],'200 OK');self.assertEqual(response[1]['Cache-Control'],'no-store')
        self.assertEqual(body['manifest']['actual_funded_assets'],'0.00')
        for k,v in [('HTTP_X_TENANT_ID','synthetic-other'),('HTTP_AUTHORIZATION',''),('REMOTE_ADDR','192.0.2.1'),('REQUEST_METHOD','POST')]:
            with self.subTest(k=k):self.assertNotEqual(request({**env,k:v})[0][0],'200 OK')
        self.auth.revoke_consent('synthetic-consent')
        self.assertTrue(request(env)[0][0].startswith('403'))
    def test_failure_does_not_poison_next_valid_read(self):
        with self.assertRaises(ValueError):emit(self.exporter,self.token,terms_hash='bad')
        self.assertEqual(emit(self.exporter,self.token)['manifest']['operational_status'],'HOLD')
