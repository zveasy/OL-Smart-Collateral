"""Strict synthetic inputs and exact frozen consumer schemas."""
from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re

SUMMARY_FIELDS = frozenset("acquisition_cost downtime_fraction entity_id equipment_id estimated_resale_value evidence_status expires_on impairment_fraction insurance_expires_on insurance_limit lien_priority location maintenance_current manufacturer_id observed_on operating_hours owner_id recovery_cost schema_version serial_number source_hash source_id synthetic useful_life_months utilization".split())
MONEY = frozenset("acquisition_cost estimated_resale_value insurance_limit recovery_cost".split())
RATIOS = frozenset("downtime_fraction impairment_fraction utilization".split())

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def text(value):
    if not isinstance(value, str) or not value.strip() or len(value)>256:
        raise ValueError("Bounded text required")
    return value

def hash_value(value):
    if not isinstance(value, str) or re.fullmatch("[0-9a-f]{64}", value) is None:
        raise ValueError("SHA256 required")
    return value

def amount(value, *, ratio=False, cents=False):
    if not isinstance(value, str) or len(value)>40 or re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",value) is None:
        raise ValueError("Unsigned fixed decimal string required")
    try: n=Decimal(value)
    except InvalidOperation as exc: raise ValueError("Invalid decimal") from exc
    if not n.is_finite() or n>Decimal("1000000000000") or (ratio and n>1):
        raise ValueError("Amount out of range")
    if cents and n*100 != (n*100).to_integral_value():
        raise ValueError("Cent precision required")
    return n

def iso(value):
    if not isinstance(value,str): raise ValueError("Date string required")
    result=date.fromisoformat(value)
    if result.isoformat()!=value: raise ValueError("Canonical ISO date required")
    return result

def validate_summary(summary, *, today):
    if type(today) is not date or not isinstance(summary,dict) or set(summary)!=SUMMARY_FIELDS:
        raise ValueError("Exact equipment summary required")
    if summary['schema_version']!='1.0' or summary['synthetic'] is not True or summary['evidence_status']!='UNVERIFIED':
        raise ValueError("Only fabricated unverified evidence")
    for key in MONEY: amount(summary[key],cents=True)
    for key in RATIOS: amount(summary[key],ratio=True)
    if type(summary['operating_hours']) is not int or not 0<=summary['operating_hours']<=10000000: raise ValueError('Invalid hours')
    for key in SUMMARY_FIELDS-MONEY-RATIOS-{'synthetic','maintenance_current','useful_life_months','operating_hours','lien_priority'}:
        text(summary[key])
    for key in ('entity_id','equipment_id','owner_id','manufacturer_id','source_id','location'):
        if not summary[key].startswith('synthetic-'): raise ValueError("Fabricated identifiers required")
    if not summary['serial_number'].startswith('SYNTHETIC-'):raise ValueError("Fabricated serial required")
    if summary['owner_id']!=summary['entity_id']: raise ValueError("Owner/entity conflict")
    if type(summary['useful_life_months']) is not int or not 1<=summary['useful_life_months']<=360:
        raise ValueError("Useful life out of bounds")
    if summary['maintenance_current'] is not True: raise ValueError("Maintenance evidence missing")
    start,end,insurance=map(iso,(summary['observed_on'],summary['expires_on'],summary['insurance_expires_on']))
    if start>today or end<today or end<start or insurance<today: raise ValueError("Expired or future evidence")
    if amount(summary['estimated_resale_value'])>amount(summary['acquisition_cost']) or amount(summary['recovery_cost'])>amount(summary['acquisition_cost']):
        raise ValueError("Recovery/residual exceeds cost")
    if type(summary['lien_priority']) is not int or summary['lien_priority']!=1:raise ValueError("Synthetic pledge conflict")
    if amount(summary['acquisition_cost'])<=0 or amount(summary['insurance_limit'])<amount(summary['acquisition_cost'])*(1-amount(summary['impairment_fraction'])):raise ValueError('Insufficient coverage')
    if amount(summary['estimated_resale_value'])>amount(summary['acquisition_cost'])*(1-amount(summary['impairment_fraction'])):raise ValueError('Residual exceeds impaired book')
    if amount(summary['downtime_fraction'])>Decimal('.10') or amount(summary['utilization'])<Decimal('.50'):raise ValueError('Equipment monitoring HOLD')
    hash_value(summary['source_hash'])
    if summary['source_hash'] != digest({k:v for k,v in summary.items() if k!='source_hash'}):
        raise ValueError('Supplemental evidence hash mismatch')
    return dict(summary)
