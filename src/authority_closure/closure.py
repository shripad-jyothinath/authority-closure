"""Compute the closure: every effect a payment object permits.

The important cases are the ones where the signed object is broader than it
looks:

- A Permit2 permit binds the spender, not the destination. The spender chooses
  where the money goes at settlement time.
- An ERC-20 approval has no deadline and can be reused until it is revoked.
- An x402 envelope can carry an inner authorization that pays a different
  address than the one the resource claims.

The closure lists those effects instead of trusting the outer description.
"""

from __future__ import annotations

from dataclasses import replace

from .effects import Effect
from .parsers import (
    Batch,
    Erc20Approval,
    PaymentObject,
    Permit2Allowance,
    Permit2Signature,
    TransferAuthorization,
    X402Payment,
)

ANY_DESTINATION = "*"


def effects_for(obj: PaymentObject) -> list[Effect]:
    if isinstance(obj, TransferAuthorization):
        return [
            Effect(
                label="eip3009",
                kind="transfer",
                source=obj.payer,
                destination=obj.payee,
                asset=obj.asset,
                amount=obj.value,
                starts_at=obj.valid_after,
                ends_at=obj.valid_before,
                reusable=False,
                rail=obj.rail,
            )
        ]

    if isinstance(obj, Permit2Signature):
        # SignatureTransfer does not sign `to`. The spender picks it.
        return [
            Effect(
                label="permit2.signature",
                kind="transfer",
                source=obj.owner,
                destination=ANY_DESTINATION,
                asset=obj.asset,
                amount=obj.amount,
                starts_at=None,
                ends_at=obj.deadline,
                reusable=False,
                rail=obj.rail,
            )
        ]

    if isinstance(obj, Permit2Allowance):
        return [
            Effect(
                label="permit2.allowance",
                kind="approval",
                source=obj.owner,
                destination=ANY_DESTINATION,
                asset=obj.asset,
                amount=obj.amount,
                starts_at=None,
                ends_at=obj.expiration,
                reusable=True,
                rail=obj.rail,
            )
        ]

    if isinstance(obj, Erc20Approval):
        return [
            Effect(
                label="erc20.approve",
                kind="approval",
                source=obj.owner,
                destination=ANY_DESTINATION,
                asset=obj.asset,
                amount=obj.amount,
                starts_at=None,
                ends_at=None,
                reusable=True,
                rail=obj.rail,
            )
        ]

    if isinstance(obj, X402Payment):
        inner = effects_for(obj.authorization)
        return [
            replace(effect, label=f"x402.{effect.label}", rail=obj.rail)
            for effect in inner
        ]

    if isinstance(obj, Batch):
        collected: list[Effect] = []
        for index, item in enumerate(obj.items):
            for effect in effects_for(item):
                collected.append(
                    replace(effect, label=f"batch[{index}].{effect.label}")
                )
        return collected

    raise TypeError(f"not a payment object: {type(obj).__name__}")


def total_exposure(effects: list[Effect]) -> int:
    return sum(effect.amount for effect in effects)
