# Synthetic collateral producer

Base: `43ad1e6223ea0cf2f1dfd16acb6adcc4043b34b1` (main). Isolated branch: `codex/omnis-capital-synthetic-export`. The divergent PR2 branch and original local source remain untouched. Bounded founder authorization permits local implementation and commits; remote push, merge and operational authority are not granted.

`integrations/omnis_capital/` adds a pure registry-to-contract exporter, fabricated supplemental equipment evidence, an in-memory fixture credential authority and a disabled-by-default WSGI read surface. It does not start a listener, import the legacy server, contact services, or execute financial actions. A trusted local harness constructs grants; API requests cannot supply roles, MFA or verification. Grants bind subject, tenant, explicit assets, purpose, audience, expiry and consent. Revocation is checked on every request. Synthetic authority is not deployed authentication or durable credential custody.

`liquidity_intelligence/service.py` separates `collateral_snapshot` from `record_collateral_report`. Both existing collateral GET routes now call the pure snapshot method. The legacy `collateral_report` command delegates to the explicit recording method so existing command clients retain their behavior. Original tests are unchanged. Legacy shared API-key/tenant-header security has not been certified or broadened; use only the separate authenticated synthetic surface for this integration.

## Contracts and financial meaning

- `OL-Smart-Collateral.valuation` 2.0: existing registry valuation, explicitly supplied residual, recovery cost, useful life and synthetic evidence lineage. No new valuation engine or appraisal claim.
- `OL-Smart-Collateral.equipment_summary` 1.0: exact frozen consumer fields and types. Supplemental financial/insurance/ownership observations are independently authored fabricated inputs. Missing, malformed, expired, disputed, conflicting ownership or inadequate coverage fails closed. A source hash detects accidental/tampered fixture changes; it is not an external signature or proof of ownership.
- Consumer baseline: `827b4957ea9ff5ea3d88566600d1afa7a8ef1e4b`; no Capital edits.
- Manifest records input/output hashes, HOLD, actual assets/funding/AUM zero and disabled forecast/Scale Mode. No trust stub `verified=True` is promoted to commercial evidence. Useful life is an explicit assumption; existing Capital monitoring owns depreciation arithmetic.
- Fixture: $1m acquisition/valuation, $100k residual and $10k recovery cost. Existing Capital monitor independently reports $90k modeled net recovery. All values are hypothetical.

`Exporter.export(token, tenant, asset_id, today=..., terms_hash=..., report_id=..., transaction_id=...)` returns `valuation`, `equipment_summary`, `manifest`. The trusted consumer must bind supplied terms_hash to its authoritative scenario; syntax validation alone does not authenticate terms. Consistent retries are deterministic. Conflicting reuse of a report identity rejects within the process; this cache is not persistent replay protection. Complete durable cross-process audit/replay acceptance remains an integration-owner requirement. No claims are made for legal title, liens, insurance verification or lender acceptance.

## Reproduction and results

Python 3.13 from the existing local Miniconda environment has the repository's dependencies. System `python3` is 3.9 and cannot collect existing union-type annotations; no source was weakened for that obsolete runtime. No dependencies were installed.

```sh
PYTHONDONTWRITEBYTECODE=1 OMNIS_CAPITAL_CHECKOUT=/path/to/pinned/OMNIS-Capital python3.13 -m pytest -q tests
```

Executed full suite with socket.connect and socket.create_connection patched to fail: **43 passed**, comprising **30 unchanged existing tests + 13 new tests**, zero skipped. Both emitted contracts traversed actual pinned Capital validators. The original liquidity regression subset also passed 11/11. Tests cover credential/consent revocation, cross-tenant/asset denial, expiry, scope/audience/purpose, missing/invalid evidence, malformed money, ownership/serial conflicts, mutation-free reads, exact wire contracts, hash tampering, conflicting report replay, no-store/disabled/read-only surface, and failure followed by a valid read. No external requests or real records.

Independent exact-commit security/financial review is pending; these author tests do not substitute for it. Remote push remains pending repository-specific permission after review and outgoing-diff scan.

## Ownership and remaining acceptance

Roles proposed, all named assignments UNASSIGNED: repository maintainer, producer contract owner, consumer contract owner, equipment/valuation/insurance data owners, security reviewer, financial reviewer, independent acceptance reviewer. Founder development authorization is not bank/legal/financial acceptance.

Reuse existing Jira: OL-171 field/provenance mapping; OL-174 accepted valuation source; OL-181 accepted insurance source; OL-182 telemetry input semantics; OL-194/226 independent review. No stories or statuses changed. Completed OL-174/181/184/188 work is not recreated. Source-owner evidence, deployed identity, durable replay retention, legal title/lien and independent acceptance remain HOLD.

## Independent-review provenance correction

The exporter now requires a latest dated registry valuation point matching the admitted supplemental observation date and current amount, with a synthetic source reference present in registry evidence references. Missing/future/stale/mismatched provenance rejects before emission; the lineage hash includes the valuation observation and source. Summary expiry supplies the explicitly fabricated evidence admission window, not a verified appraisal lifetime. Original source scalar values can no longer be silently relabeled with a fresh summary date.
