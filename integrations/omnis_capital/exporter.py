"""Pure registry reads with explicitly supplied fabricated supplemental evidence."""
from copy import deepcopy
from datetime import date
from .auth import Authority
from .contracts import validate_summary, amount, digest, hash_value, text, iso

SOURCE_VERSION="omnis-collateral-1.0"

class Exporter:
    def __init__(self, registry, authority, summaries):
        if not isinstance(authority,Authority): raise ValueError("Authority required")
        self.registry=registry
        self.authority=authority
        self.summaries=deepcopy(summaries)
        self._report_hashes={}  # Process-local duplicate protection, not durable audit.

    def export(self, token, tenant, asset_id, *, today, terms_hash, report_id, transaction_id):
        self.authority.authorize(token,tenant,asset_id,today=today)
        hash_value(terms_hash)
        for value in (report_id,transaction_id):
            text(value)
            if not value.startswith('synthetic-'):raise ValueError("Fabricated report identity required")
        asset=self.registry.get(tenant,asset_id)
        if asset is None:raise LookupError("Asset not found")
        if asset.tenant_id!=tenant or asset.asset_id!=asset_id or str(getattr(asset.asset_class,'value',asset.asset_class))!='equipment':
            raise ValueError("Registry identity/class mismatch")
        key=(tenant,asset_id)
        if key not in self.summaries:raise ValueError("Missing supplemental evidence")
        summary=validate_summary(self.summaries[key],today=today)
        if summary['entity_id']!=tenant or summary['equipment_id']!=asset_id:
            raise ValueError("Supplemental identity mismatch")
        # Source record is only a fabricated registry snapshot, never an appraisal.
        valuation=str(asset.current_valuation)
        value=amount(valuation,cents=True)
        # A current scalar alone has no observation provenance. Require the latest
        # dated point to be the exact observation admitted by the synthetic summary.
        if not asset.historical_valuations:
            raise ValueError("Missing dated valuation evidence")
        point=asset.historical_valuations[-1]
        if (iso(point.period)!=iso(summary['observed_on']) or iso(point.period)>today
                or amount(str(point.value),cents=True)!=value
                or not point.source.startswith('synthetic-')
                or point.source not in asset.evidence_references):
            raise ValueError("Valuation observation/provenance mismatch")
        if value<=0 or amount(summary['estimated_resale_value'])>value or amount(summary['recovery_cost'])>value:
            raise ValueError("Invalid recovery valuation")
        # Reject duplicate fabricated serial ownership, not a claim of legal lien perfection.
        for other_key,other in self.summaries.items():
            if other_key!=key and other.get('serial_number')==summary['serial_number']:
                raise ValueError("Duplicate serial ownership")
        expiry=min(iso(summary['expires_on']),iso(summary['insurance_expires_on'])).isoformat()
        lineage=digest({'summary':summary,'valuation':valuation,'tenant':tenant,'asset':asset_id,'valuation_observed_on':point.period,'valuation_source':point.source})
        payload={'asset_id':asset_id,'currency':'USD','valuation':valuation,
                 'residual_value':summary['estimated_resale_value'],'recovery_cost':summary['recovery_cost'],
                 'useful_life_months':summary['useful_life_months'],'valuation_evidence_ref':'synthetic-'+lineage}
        common={'synthetic':True,'environment':'development','entity_id':tenant,'source_id':summary['source_id'],
                'source_version':SOURCE_VERSION,'as_of':summary['observed_on'],'expires_on':expiry,'evidence_status':'UNVERIFIED'}
        document={**common,'schema_version':'2.0','kind':'OL-Smart-Collateral.valuation',
                  'report_id':report_id,'terms_hash':terms_hash,'payload':payload}
        packet={**common,'schema_version':'1.0','kind':'OL-Smart-Collateral.equipment_summary',
                'transaction_id':transaction_id,'source_hash':digest(summary),'payload':summary}
        output_hash=digest({'valuation':document,'equipment_summary':packet})
        identity=(tenant,report_id)
        if identity in self._report_hashes and self._report_hashes[identity]!=output_hash:
            raise ValueError('Conflicting report replay')
        self._report_hashes[identity]=output_hash
        return {'valuation':document,'equipment_summary':packet,
                'manifest':{'schema_version':'1.0','input_hash':lineage,'valuation_hash':digest(document),
                            'summary_hash':digest(packet),'commercial_status':'HOLD','operational_status':'HOLD',
                            'actual_funded_assets':'0.00','committed_bank_funding':'0.00','third_party_aum':'0.00',
                            'forecast_inclusion':False,'scale_mode_active':False,'source_owner_accepted':False}}
