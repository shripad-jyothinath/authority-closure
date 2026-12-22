"""The effect model.

An `Effect` is one thing a payment object permits: a transfer of an amount to a
destination, or an approval that lets someone else transfer later. The closure
of an object is the set of effects it permits, including the ones hidden behind
an envelope.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

UNBOUNDED_THRESHOLD = 2**255


@dataclass(frozen=True)
class Effect:
    label: str
    kind: str  # "transfer" or "approval"
    source: str
    destination: str
    asset: str
    amount: int
    starts_at: datetime | None
    ends_at: datetime | None
    reusable: bool
    rail: str

    @property
    def unbounded(self) -> bool:
        return self.amount >= UNBOUNDED_THRESHOLD

    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "kind": self.kind,
            "source": self.source,
            "destination": self.destination,
            "asset": self.asset,
            "amount": str(self.amount),
            "startsAt": self.starts_at.isoformat() if self.starts_at else None,
            "endsAt": self.ends_at.isoformat() if self.ends_at else None,
            "reusable": self.reusable,
            "rail": self.rail,
            "unbounded": self.unbounded,
        }


@dataclass(frozen=True)
class Violation:
    code: str
    detail: str
    effect: str = "-"
    severity: str = "error"

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "detail": self.detail,
            "effect": self.effect,
            "severity": self.severity,
        }

    def __str__(self) -> str:
        where = f" [{self.effect}]" if self.effect != "-" else ""
        return f"{self.code}{where}: {self.detail}"
