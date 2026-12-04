"""Compare the closure of a payment object against a mandate.

Every check here is containment. If the object permits an effect the mandate
does not cover, the object is out of scope, even when every signature is valid.
"""

from __future__ import annotations

from dataclasses import replace

from .closure import effects_for, total_exposure
from .effects import Effect, Violation
from .mandate_view import MandateView
from .parsers import (
    Batch,
    Erc20Approval,
    PaymentObject,
    Permit2Allowance,
    Permit2Signature,
    TransferAuthorization,
    X402Payment,
)


def nonces_for(obj: PaymentObject) -> list[str]:
    """Every nonce the object presents, with a rail prefix for Permit2."""
    if isinstance(obj, (TransferAuthorization,)):
        return [obj.nonce]
    if isinstance(obj, (Permit2Signature, Permit2Allowance)):
        return [f"permit2:{obj.nonce}"]
    if isinstance(obj, X402Payment):
        return nonces_for(obj.authorization)
    if isinstance(obj, Batch):
        collected: list[str] = []
        for item in obj.items:
            collected.extend(nonces_for(item))
        return collected
    return []


def check_object(obj: PaymentObject, mandate: MandateView) -> list[Violation]:
    violations: list[Violation] = []

    if isinstance(obj, X402Payment):
        if obj.pay_to != obj.authorization.payee:
            violations.append(
                Violation(
                    "authority.mismatch",
                    f"resource claims payTo {obj.pay_to}, "
                    f"authorization pays {obj.authorization.payee}",
                    "x402",
                )
            )
        if obj.amount != obj.authorization.value:
            violations.append(
                Violation(
                    "authority.mismatch",
                    f"resource claims {obj.amount}, authorization moves "
                    f"{obj.authorization.value}",
                    "x402",
                )
            )

    effects = effects_for(obj)

    for effect in effects:
        violations.extend(_check_effect(effect, mandate))

    if len(effects) > 1 and total_exposure(effects) > mandate.per_tx:
        violations.append(
            Violation(
                "authority.total",
                f"one settlement exposes {total_exposure(effects)} across "
                f"{len(effects)} effects, per-tx cap is {mandate.per_tx}",
                "closure",
            )
        )

    return violations


def _check_effect(effect: Effect, mandate: MandateView) -> list[Violation]:
    problems: list[Violation] = []
    label = effect.label

    def add(code: str, detail: str) -> None:
        problems.append(Violation(code, detail, label))

    if effect.source != mandate.subject:
        add(
            "authority.source",
            f"funds move from {effect.source}, mandate subject is {mandate.subject}",
        )

    if effect.destination == "*":
        add(
            "authority.destination",
            "the object does not bind a destination; the spender chooses it",
        )
    elif effect.destination not in mandate.audience:
        add(
            "authority.destination",
            f"{effect.destination} is not in the mandate audience",
        )

    if effect.asset != mandate.asset:
        add("authority.asset", f"asset is {effect.asset}, mandate is {mandate.asset}")

    if effect.rail not in mandate.rails:
        add("authority.rail", f"rail {effect.rail} is not allowed by the mandate")

    if effect.amount == 0:
        add("authority.amount.zero", "zero-value effect is a no-op or a probe")
    elif effect.amount > mandate.per_tx:
        add(
            "authority.amount",
            f"effect can move {effect.amount}, per-tx cap is {mandate.per_tx}",
        )

    if effect.unbounded:
        add(
            "authority.unbounded",
            "effect amount is at or above 2^255; treat it as unlimited",
        )

    if effect.reusable:
        add(
            "authority.reuse",
            "reusable approval is not bounded by the mandate's use count",
        )

    if effect.starts_at is None:
        add(
            "authority.window.start",
            "effect has no lower time bound, so it is valid before the mandate",
        )
    elif effect.starts_at < mandate.valid_from:
        add(
            "authority.window.start",
            f"effect starts {effect.starts_at.isoformat()}, "
            f"mandate starts {mandate.valid_from.isoformat()}",
        )

    if effect.ends_at is None:
        add(
            "authority.window.end",
            "effect has no expiry, so it outlives the mandate",
        )
    elif effect.ends_at > mandate.expires_at:
        add(
            "authority.window.end",
            f"effect ends {effect.ends_at.isoformat()}, "
            f"mandate ends {mandate.expires_at.isoformat()}",
        )

    return problems


def check_batch(objects: list[PaymentObject], mandate: MandateView) -> list[Violation]:
    """Check a sequence of objects as one spending session.

    Per-object checks cannot see the aggregate. This adds the budget, use count,
    and nonce checks that need memory of the previous objects.
    """
    violations: list[Violation] = []

    for index, obj in enumerate(objects):
        for violation in check_object(obj, mandate):
            violations.append(
                replace(violation, effect=f"[{index}] {violation.effect}")
            )

    exposure = sum(total_exposure(effects_for(obj)) for obj in objects)
    if exposure > mandate.total:
        violations.append(
            Violation(
                "authority.budget",
                f"session exposes {exposure}, mandate total is {mandate.total}",
                "session",
            )
        )

    if len(objects) > mandate.max_uses:
        violations.append(
            Violation(
                "authority.uses",
                f"session has {len(objects)} settlements, mandate allows "
                f"{mandate.max_uses}",
                "session",
            )
        )

    seen: dict[str, int] = {}
    for index, obj in enumerate(objects):
        for nonce in nonces_for(obj):
            if nonce in seen:
                violations.append(
                    Violation(
                        "authority.nonce.replay",
                        f"nonce {nonce} appears in object {seen[nonce]} and {index}",
                        f"[{index}]",
                    )
                )
            else:
                seen[nonce] = index

    return violations
