"""Fixture credential authority: server-held grants, no caller role assertions."""
from dataclasses import dataclass
from datetime import date
import secrets

@dataclass(frozen=True)
class Grant:
    subject: str
    tenant: str
    asset_ids: frozenset[str]
    expires_on: date
    consent_id: str
    audience: str = "omnis-collateral"
    purpose: str = "synthetic_financing_review"
    scope: str = "collateral:read"

class Authority:
    """In-memory synthetic authority. No production identity or durable custody claim."""
    def __init__(self):
        self._grants = {}
        self._revoked = set()
        self._revoked_consents = set()

    def issue(self, grant):
        if not isinstance(grant, Grant) or type(grant.expires_on) is not date:
            raise ValueError("Typed grant required")
        if not all(isinstance(s, str) and s.startswith("synthetic-") for s in
                   (grant.subject, grant.tenant, grant.consent_id)):
            raise ValueError("Fabricated identity required")
        if type(grant.asset_ids) is not frozenset or not grant.asset_ids or any(
                not isinstance(a, str) or not a.startswith("synthetic-") for a in grant.asset_ids):
            raise ValueError("Explicit fabricated asset grants required")
        token = secrets.token_urlsafe(32)
        self._grants[token] = grant
        return token

    def revoke(self, token):
        self._revoked.add(token)

    def revoke_consent(self, consent_id):
        self._revoked_consents.add(consent_id)

    def authorize(self, token, tenant, asset_id, *, today):
        if type(today) is not date or not isinstance(token, str):
            raise PermissionError("Invalid authority context")
        grant = self._grants.get(token)
        if (grant is None or token in self._revoked or
            grant.consent_id in self._revoked_consents or grant.expires_on < today or
            grant.tenant != tenant or asset_id not in grant.asset_ids or
            grant.audience != "omnis-collateral" or grant.scope != "collateral:read" or
            grant.purpose != "synthetic_financing_review"):
            raise PermissionError("Read denied")
        return grant
