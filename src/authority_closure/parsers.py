"""Parsers for the payment objects this tool understands.

The input is JSON, not calldata. Each `kind` corresponds to a signing flow that
an agent rail actually uses. Amounts are integer base units. Times accept unix
seconds (as the contracts do) or ISO-8601 strings (as humans do).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

MAX_UINT256 = 2**256 - 1


class ParseError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def _string(raw: dict, key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ParseError("object.field", f"{key} must be a non-empty string")
    return value


def _integer(raw: dict, key: str) -> int:
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParseError("object.field", f"{key} must be an integer")
    return value


def _amount(raw: dict, key: str = "amount", *, allow_unlimited: bool = False) -> int:
    value = raw.get(key)
    if value == "unlimited" and allow_unlimited:
        return MAX_UINT256
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParseError("object.amount", f"{key} must be an integer")
    if value < 0:
        raise ParseError("object.amount", f"{key} cannot be negative")
    return value


def _time(raw: dict, key: str, *, zero_is_none: bool = False) -> datetime | None:
    value = raw.get(key)
    if isinstance(value, bool):
        raise ParseError("object.time", f"{key} must be a timestamp")
    if isinstance(value, int):
        if value == 0 and zero_is_none:
            return None
        if value <= 0:
            raise ParseError("object.time", f"{key} must be a positive timestamp")
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ParseError("object.time", f"{key} is not ISO-8601: {value!r}") from exc
        if parsed.tzinfo is None:
            raise ParseError("object.time", f"{key} needs an explicit timezone")
        return parsed.astimezone(timezone.utc)
    raise ParseError("object.time", f"{key} is required")


@dataclass(frozen=True)
class TransferAuthorization:
    """EIP-3009 transferWithAuthorization."""

    payer: str
    payee: str
    value: int
    asset: str
    valid_after: datetime | None
    valid_before: datetime | None
    nonce: str
    chain_id: int | None
    rail: str = "eip3009"


@dataclass(frozen=True)
class Permit2Signature:
    """Permit2 SignatureTransfer: one-shot, exact amount."""

    owner: str
    spender: str
    asset: str
    amount: int
    nonce: int
    deadline: datetime
    rail: str = "permit2"


@dataclass(frozen=True)
class Permit2Allowance:
    """Permit2 AllowanceTransfer: reusable up to amount until expiration."""

    owner: str
    spender: str
    asset: str
    amount: int
    nonce: int
    expiration: datetime | None
    rail: str = "permit2"


@dataclass(frozen=True)
class Erc20Approval:
    """approve(spender, amount). No expiry, reusable, often unlimited."""

    owner: str
    spender: str
    asset: str
    amount: int
    rail: str = "erc20-transfer"


@dataclass(frozen=True)
class X402Payment:
    """An x402 payment: an outer claim plus the authorization that settles it."""

    resource: str
    pay_to: str
    amount: int
    authorization: TransferAuthorization
    rail: str = "x402"


@dataclass(frozen=True)
class Batch:
    """Several objects presented as one settlement."""

    items: tuple[Any, ...]
    rail: str = "batch"


PaymentObject = (
    TransferAuthorization
    | Permit2Signature
    | Permit2Allowance
    | Erc20Approval
    | X402Payment
    | Batch
)


def _parse_eip3009(raw: dict) -> TransferAuthorization:
    return TransferAuthorization(
        payer=_string(raw, "from"),
        payee=_string(raw, "to"),
        value=_amount(raw, "value"),
        asset=_string(raw, "asset"),
        valid_after=_time(raw, "validAfter", zero_is_none=True),
        valid_before=_time(raw, "validBefore"),
        nonce=_string(raw, "nonce"),
        chain_id=raw.get("chainId"),
    )


def _parse_permit2_signature(raw: dict) -> Permit2Signature:
    return Permit2Signature(
        owner=_string(raw, "owner"),
        spender=_string(raw, "spender"),
        asset=_string(raw, "asset"),
        amount=_amount(raw),
        nonce=_integer(raw, "nonce"),
        deadline=_time(raw, "deadline"),
    )


def _parse_permit2_allowance(raw: dict) -> Permit2Allowance:
    expiration = _time(raw, "expiration", zero_is_none=True)
    return Permit2Allowance(
        owner=_string(raw, "owner"),
        spender=_string(raw, "spender"),
        asset=_string(raw, "asset"),
        amount=_amount(raw),
        nonce=_integer(raw, "nonce"),
        expiration=expiration,
    )


def _parse_erc20_approval(raw: dict) -> Erc20Approval:
    return Erc20Approval(
        owner=_string(raw, "owner"),
        spender=_string(raw, "spender"),
        asset=_string(raw, "asset"),
        amount=_amount(raw, allow_unlimited=True),
    )


def _parse_x402(raw: dict) -> X402Payment:
    inner = raw.get("authorization")
    if not isinstance(inner, dict):
        raise ParseError("object.x402", "authorization must be an object")
    return X402Payment(
        resource=_string(raw, "resource"),
        pay_to=_string(raw, "payTo"),
        amount=_amount(raw),
        authorization=_parse_eip3009(inner),
    )


def parse_object(raw: Any) -> PaymentObject:
    if not isinstance(raw, dict):
        raise ParseError("object.shape", "expected a JSON object")
    kind = raw.get("kind")
    if kind == "eip3009":
        return _parse_eip3009(raw)
    if kind == "permit2-signature":
        return _parse_permit2_signature(raw)
    if kind == "permit2-allowance":
        return _parse_permit2_allowance(raw)
    if kind == "erc20-approve":
        return _parse_erc20_approval(raw)
    if kind == "x402":
        return _parse_x402(raw)
    if kind == "batch":
        items = raw.get("items")
        if not isinstance(items, list) or not items:
            raise ParseError("object.batch", "items must be a non-empty list")
        return Batch(items=tuple(parse_object(item) for item in items))
    raise ParseError("object.kind", f"unknown kind: {kind!r}")
