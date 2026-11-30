"""Isolated WSGI GET surface; no legacy server imports or listener startup."""
import json
from urllib.parse import parse_qs

class ReadOnlyApp:
    def __init__(self, exporter, *, today, terms_hash, enabled=False):
        self.exporter=exporter;self.today=today;self.terms_hash=terms_hash;self.enabled=enabled

    def __call__(self,environ,start_response):
        status='200 OK'
        try:
            if not self.enabled:raise PermissionError('Disabled')
            if environ.get('REMOTE_ADDR') not in {'127.0.0.1','::1'}:raise PermissionError('Loopback only')
            if environ.get('REQUEST_METHOD')!='GET':
                status='405 Method Not Allowed'; result={'error':'Read-only endpoint'}
            elif environ.get('PATH_INFO')!='/synthetic/collateral':
                status='404 Not Found';result={'error':'Unknown endpoint'}
            else:
                q=parse_qs(environ.get('QUERY_STRING',''),strict_parsing=True)
                if set(q)!={'asset_id','report_id','transaction_id'} or any(len(v)!=1 for v in q.values()):
                    raise ValueError('Exact query required')
                header=environ.get('HTTP_AUTHORIZATION','')
                if not header.startswith('Bearer '):raise PermissionError('Credential required')
                result=self.exporter.export(header[7:],environ.get('HTTP_X_TENANT_ID',''),q['asset_id'][0],
                    today=self.today(),terms_hash=self.terms_hash,report_id=q['report_id'][0],transaction_id=q['transaction_id'][0])
        except PermissionError:
            status='403 Forbidden';result={'error':'Read denied','operational_status':'HOLD'}
        except (ValueError,LookupError):
            status='422 Unprocessable Entity';result={'error':'Evidence unavailable or invalid','operational_status':'HOLD'}
        body=json.dumps(result,sort_keys=True,allow_nan=False).encode()
        start_response(status,[('Content-Type','application/json'),('Cache-Control','no-store'),('Content-Length',str(len(body)))])
        return [body]
