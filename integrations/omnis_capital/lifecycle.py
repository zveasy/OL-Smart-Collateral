"""Case-bound actual producer calls; no replacement source fixtures."""
from copy import deepcopy
from .lifecycle_contracts import context, wrap
from .exporter import Exporter

class LifecycleExporter:
    def __init__(self, exporter, expected_context, source_revision, barrier):
        if not isinstance(exporter,Exporter) or not callable(barrier):raise TypeError('Trusted producer and disclosure barrier required')
        self.exporter=exporter;self.expected=deepcopy(expected_context);self.revision=source_revision;self.barrier=barrier
        context(self.expected,self.expected)
    def export(self, ctx, token, *, today, report_id):
        ctx=context(ctx,self.expected)
        def produce():
            payload=self.exporter.export(token,ctx['operator_id'],ctx['equipment_asset_id'],today=today,terms_hash=ctx['terms_hash'],report_id=report_id,transaction_id=ctx['transaction_id'])
            if payload['equipment_summary']['payload']['manufacturer_id']!=ctx['manufacturer_id']:raise PermissionError('Manufacturer binding mismatch')
            return wrap(ctx,self.revision,payload)
        return self.barrier(deepcopy(ctx),produce)


def run_lifecycle(manifest, output_dir, barrier, *, source_revision):
    """Create genuinely registered fabricated source records from shared inputs."""
    from pathlib import Path
    from datetime import date
    from decimal import Decimal
    from .auth import Authority,Grant
    from .contracts import digest
    from .pledge_store import PledgeStore
    from liquidity_intelligence.asset_registry import AssetRecord,AssetClass
    from liquidity_intelligence.service import LiquidityIntelligenceService
    ctx={k:deepcopy(v) for k,v in manifest.items() if k!='terms'}
    context(ctx,ctx)
    if digest(manifest['terms'])!=ctx['terms_hash']:raise ValueError('Terms fingerprint mismatch')
    root=Path(output_dir);root.mkdir(parents=True,exist_ok=True)
    entity=ctx['operator_id'];asset=ctx['equipment_asset_id']
    summary=dict(schema_version='1.0',synthetic=True,evidence_status='UNVERIFIED',entity_id=entity,equipment_id=asset,manufacturer_id=ctx['manufacturer_id'],serial_number='SYNTHETIC-ROBOT-UTL-001',location='synthetic-site-utl-001',owner_id=entity,acquisition_cost=manifest['terms']['equipment_cost'],useful_life_months=84,operating_hours=1000,utilization='0.80',downtime_fraction='0.05',impairment_fraction='0.00',estimated_resale_value='100000.00',insurance_limit='1000000.00',recovery_cost='10000.00',maintenance_current=True,lien_priority=1,observed_on='2026-11-29',expires_on='2026-12-29',insurance_expires_on='2026-12-29',source_id='synthetic-collateral-utl-001')
    summary['source_hash']=digest(summary)
    service=LiquidityIntelligenceService(store_path=root/'registry.jsonl')
    if service.assets.get(entity,asset) is None:
        service.assets.register(entity,AssetRecord(asset_id=asset,asset_class=AssetClass.EQUIPMENT,ownership_percentage=100,current_valuation=manifest['terms']['equipment_cost'],evidence_references=['synthetic-valuation-utl-001']))
        service.assets.update_valuation(entity,asset,'2026-11-29',Decimal(manifest['terms']['equipment_cost']),source='synthetic-valuation-utl-001')
    auth=Authority();token=auth.issue(Grant('synthetic-reader-utl-001',entity,frozenset({asset}),date(2027,1,1),'synthetic-consent-utl-001'))
    producer=LifecycleExporter(Exporter(service.assets,auth,{(entity,asset):summary}),ctx,source_revision,barrier)
    result=producer.export(ctx,token,today=date(2026,11,29),report_id='synthetic-collateral-report-utl-001')
    def authorize(actor,action,current):
        if actor!='synthetic-collateral-owner-utl-001' or action!='reserve':return False
        return barrier(current,lambda:True)
    store=PledgeStore(root/'pledges.sqlite',authorize)
    try:result['reservation']=store.reserve(ctx,serial_number=summary['serial_number'],reservation_id='synthetic-pledge-utl-001',actor='synthetic-collateral-owner-utl-001')
    finally:store.close()
    return result
