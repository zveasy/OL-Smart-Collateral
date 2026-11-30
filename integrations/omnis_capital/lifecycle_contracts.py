"""Context binding for synthetic wrappers; transport authority remains Veil."""
from copy import deepcopy
import re
from .contracts import digest

IDENTITIES = ('case_id','borrower_id','manufacturer_id','operator_id','equipment_asset_id','financing_application_id','transaction_id')
BINDINGS = IDENTITIES + ('terms_version','terms_hash')

CONTEXT_FIELDS = ('schema_version','case_id','borrower_id','manufacturer_id','operator_id','equipment_asset_id','financing_application_id','transaction_id','lender_id','terms_version','terms_hash','evidence_version','consent_version','correlation_id','event_sequence','synthetic','evidence_status','source_owner_acceptance')

def context(value, expected):
    for record in (value,expected):
        if type(record) is not dict or set(record)!=set(CONTEXT_FIELDS):raise ValueError('Exact registered context fields required')
        if record['schema_version']!='ol.unified-transaction.1' or record['synthetic'] is not True or record['evidence_status']!='UNVERIFIED' or record['source_owner_acceptance']!='PROVISIONAL_NOT_ACCEPTED':raise ValueError('Unverified synthetic context required')
        for key in ('case_id','borrower_id','manufacturer_id','operator_id','equipment_asset_id','financing_application_id','transaction_id','correlation_id'):
            if type(record[key]) is not str or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',record[key]):raise ValueError('Bounded ASCII identifier required')
        lender=record['lender_id']
        if lender is not None and (type(lender) is not str or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',lender)):raise ValueError('Bounded lender identity required')
        for key in ('terms_version','evidence_version','consent_version','event_sequence'):
            if type(record[key]) is not int or not 1<=record[key]<=9007199254740991:raise ValueError('Positive interoperable integer version required')
        if type(record['terms_hash']) is not str or not re.fullmatch('[0-9a-f]{64}',record['terms_hash']):raise ValueError('Terms fingerprint required')
    # The enrolled snapshot authorizes exact versions. Progression requires a new
    # trusted snapshot; a caller cannot bump an evidence/event version on retry.
    if value!=expected:raise PermissionError('Registered context/version mismatch')
    return deepcopy(value)

def wrap(ctx, source_revision, payload):
    if type(source_revision) is not str or not re.fullmatch('[0-9a-f]{40}',source_revision):raise ValueError('Exact source revision required')
    return dict(schema_version='ol.lifecycle-source.1',context=deepcopy(ctx),source_id='OL-Smart-Collateral',source_revision=source_revision,payload=payload,payload_hash=digest(payload),synthetic=True,evidence_status='UNVERIFIED',source_owner_acceptance='PROVISIONAL_NOT_ACCEPTED',commercial_status='HOLD',operational_status='HOLD')
