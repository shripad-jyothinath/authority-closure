"""The mandate body this tool checks against.

Signature verification lives in mandate-spec. This module consumes a verified
body and exposes only the fields authority closure needs. Keeping it local lets
the checker work against any implementation of the schema, not just the Python
one.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class MandateView:
    mandate_id: str
    subject: str
    audience: frozenset[str]
    asset: str
    network: str
    per_tx: int
    total: int
    max_uses: int
    valid_from: datetime
    expires_at: datetime
    rails: frozenset[str]

    @classmethod
    def from_dict(cls, raw: Any) -> "MandateView":
        if not isinstance(raw, dict):
            raise ValueError("mandate must be an object")
        body = raw.get("mandate", raw)
        if not isinstance(body, dict):
            raise ValueError("mandate must be an object")
        try:
            limits = body["limits"]
            return cls(
                mandate_id=body["mandateId"],
                subject=body["subject"],
                audience=frozenset(body["audience"]),
                asset=body["asset"],
                network=body["network"],
                per_tx=int(limits["perTx"]),
                total=int(limits["total"]),
                max_uses=int(limits["maxUses"]),
                valid_from=_parse(body["validFrom"]),
                expires_at=_parse(body["expiresAt"]),
                rails=frozenset(body["rails"]),
            )
        except (KeyError, TypeError) as exc:
            raise ValueError(f"mandate is missing a field: {exc}") from exc

    @property
    def budget_units(self) -> int:
        return self.total


def _parse(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("mandate times must carry a timezone")
    return parsed.astimezone(timezone.utc)
