# Cross-repository CI qualification — local only

The corrected workflow targets only `codex/ci-qualification-v1` pushes. It retains least-privilege `contents: read`, pinned Actions, bounded timeout and no deployment/live-provider step. It does not run for fork pull requests or expose checkout credentials to untrusted PR code. There was no remote push, dispatch, variable change or credential provisioning during local qualification.

## Corrections and validation

64 pytest tests pass, zero skipped. Clean setup found incompatible eth-utils1.10.0/eth-hash0.7.1 pins; compatible eth-hash0.3.3 is now locked. The dependency lock was resolved and installed in an isolated environment; existing application requirements are unchanged. Pytest discovery is explicitly confined to owned `tests/`, with a poisoned nested-consumer collection probe; the `_ci/capital-baseline` checkout is not recursively collected. Existing pytest unknown asyncio configuration and Starlette deprecation warnings remain nonfatal.

Three Python producer lanes require the exact frozen Capital consumer commit `827b4957ea9ff5ea3d88566600d1afa7a8ef1e4b`. The CI runner checks its full SHA, clean tree and exact repository owner before loading tests; absent/wrong checkout fails rather than silently skipping compatibility. These consumer checks are distinct from Capital's eight legacy producer-consumer tests and from the new same-case lifecycle pins.

The Python CI runner disallows live-provider opt-ins and blocks non-loopback socket connections and DNS in its process. This is a defense-in-depth test guard, not an operating-system sandbox; known subprocess compatibility harnesses are separately pinned offline code. Veil permits only five exact baseline live-service test IDs/reasons (SharePoint, FDIC, FFIEC, bank M&A and NIC). Unexpected skips or missing named live exclusions fail qualification. DigitalTwin and Collateral permit no skips. No baseline tests were removed or weakened.

Veil and Collateral install CI-only locked package versions during setup; functional tests make no dependency downloads. Existing application requirements/lockfiles are untouched. Locks fix resolved versions, not a claim of hash-verified hermetic builds or Linux execution on this macOS host. DigitalTwin needs only the standard library. Dashboard uses its existing npm lockfile and `npm ci --ignore-scripts --no-audit --no-fund`, then existing tests/build/lint. Local actionlint1.7.12 validates workflow expressions/schema; remote Linux execution remains unobserved.

## Exact remote actions requiring separate approval

1. Independently approve the final repository-specific commit and push only that SHA to `refs/heads/codex/ci-qualification-v1`; no force, merge, deployment or tag.
2. Before any CI opt-in, the owner must confirm a platform billing control that hard-stops Actions overage at zero spend (or equivalent verified included-only policy). A budget alert or a repository variable is not proof of prevention. If this cannot be confirmed, keep workflows disabled and retain local qualification only.
3. Only after that evidence, separately authorize setting both repository variables `OMNIS_FREE_CI_ENABLED=true` and `OMNIS_ZERO_SPEND_CONFIRMED=true`. Neither is set by this work. Variables record approval, not a billing enforcement mechanism.
4. Veil, Collateral and DigitalTwin need a short-lived GitHub App installation token or equivalent owner-provisioned read-only token limited to `zveasy/OMNIS-Capital`, with Contents:read plus required Metadata:read only. Store as `OMNIS_REPOSITORY_READ_TOKEN`; grant no write/admin/workflow permission. Checkout uses `persist-credentials:false`; the token is passed only to the exact checkout step and a presence check, never test environment. Dashboard requires no cross-repository token.
5. Owner approves the specific branch push that triggers the gated workflow after configuration, or a separately scoped trigger addition/re-run. This task does not dispatch workflows or enable existing unrelated workflows. Check all other repository push triggers and billing controls before remote publication.

All financial/identity/application source is unchanged. The same-case financial lifecycle remains HOLD_INCOMPLETE_LIFECYCLE, with missing$25,000 OMNIS/$7,500 customer liquidity evidence. Commercial and operational HOLD, zero actual funding/assets/AUM/distributable profits, disabled forecasts and ScaleMode remain. CI success cannot create source-owner or commercial acceptance.
