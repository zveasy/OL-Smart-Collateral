"""Context binding for synthetic wrappers; transport authority remains Veil."""
from copy import deepcopy
import re
from .contracts import digest

IDENTITIES = ('case_id','borrower_id','manufacturer_id','operator_id','equipment_asset_id','financing_application_id','transaction_id')
BINDINGS = IDENTITIES + ('terms_version','terms_hash')

def context(value, expected):
    if type(value) is not dict or type(expected) is not dict or set(value)!=set(expected):
        raise ValueError('Exact enrolled context required')
    if value.get('schema_version')!='ol.unified-transaction.1' or value.get('synthetic') is not True or value.get('evidence_status')!='UNVERIFIED' or value.get('source_owner_acceptance')!='PROVISIONAL_NOT_ACCEPTED':raise ValueError('Unverified synthetic context required')
    for key in IDENTITIES:
        item=value.get(key)
        if type(item) is not str or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',item):
            raise ValueError('Bounded identity required')
    for key in BINDINGS:
        if value.get(key)!=expected.get(key):raise PermissionError('Context binding mismatch: '+key)
    if type(value['terms_version']) is not int or value['terms_version']<1:raise ValueError('Terms version required')
    if not re.fullmatch('[0-9a-f]{64}',value['terms_hash']):raise ValueError('Terms hash required')
    for key in ('evidence_version','consent_version','event_sequence'):
        if type(value.get(key)) is not int or value[key]<1:raise ValueError('Current evidence and consent required')
    if value.get('lender_id')!=expected.get('lender_id') or value['consent_version']!=expected['consent_version']:
        raise PermissionError('Consent context mismatch')
    return deepcopy(value)

def wrap(ctx, source_revision, payload):
    if type(source_revision) is not str or not re.fullmatch('[0-9a-f]{40}',source_revision):raise ValueError('Exact source revision required')
    return dict(schema_version='ol.lifecycle-source.1',context=deepcopy(ctx),source_id='OL-Smart-Collateral',source_revision=source_revision,payload=payload,payload_hash=digest(payload),synthetic=True,evidence_status='UNVERIFIED',source_owner_acceptance='PROVISIONAL_NOT_ACCEPTED',commercial_status='HOLD',operational_status='HOLD')
