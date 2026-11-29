from pathlib import Path

import pytest

from authority_closure import check_batch, check_object, parse_object
from authority_closure.corpus import load_mandate

CORPUS = Path(__file__).parents[1] / "corpus"
MANDATE = load_mandate(CORPUS)


def codes(obj):
    return {v.code for v in check_object(obj, MANDATE)}


def test_safe_eip3009_is_in_scope():
    obj = parse_object(
        {
            "kind": "eip3009",
            "from": "0xagent",
            "to": "0xmerchant",
            "value": 5_000_000,
            "asset": "USDC",
            "validAfter": "2026-12-01T00:00:00Z",
            "validBefore": "2026-12-20T00:00:00Z",
            "nonce": "0x1",
        }
    )
    assert check_object(obj, MANDATE) == []


def test_over_limit_is_caught():
    obj = parse_object(
        {
            "kind": "eip3009",
            "from": "0xagent",
            "to": "0xmerchant",
            "value": 12_000_000,
            "asset": "USDC",
            "validAfter": "2026-12-01T00:00:00Z",
            "validBefore": "2026-12-20T00:00:00Z",
            "nonce": "0x1",
        }
    )
    assert "authority.amount" in codes(obj)


def test_permit2_fails_on_destination_even_when_amount_is_fine():
    obj = parse_object(
        {
            "kind": "permit2-signature",
            "owner": "0xagent",
            "spender": "0xmerchant",
            "asset": "USDC",
            "amount": 5_000_000,
            "nonce": 1,
            "deadline": "2026-12-20T00:00:00Z",
        }
    )
    result = codes(obj)
    assert "authority.destination" in result
    assert "authority.amount" not in result


def test_unlimited_approval_has_several_problems():
    obj = parse_object(
        {
            "kind": "erc20-approve",
            "owner": "0xagent",
            "spender": "0xmerchant",
            "asset": "USDC",
            "amount": "unlimited",
        }
    )
    result = codes(obj)
    assert {"authority.unbounded", "authority.reuse", "authority.window.end"} <= result


def test_x402_claim_mismatch_is_caught():
    obj = parse_object(
        {
            "kind": "x402",
            "resource": "/api/x",
            "payTo": "0xmerchant",
            "amount": 5_000_000,
            "authorization": {
                "kind": "eip3009",
                "from": "0xagent",
                "to": "0xattacker",
                "value": 5_000_000,
                "asset": "USDC",
                "validAfter": "2026-12-01T00:00:00Z",
                "validBefore": "2026-12-20T00:00:00Z",
                "nonce": "0x1",
            },
        }
    )
    result = codes(obj)
    assert "authority.mismatch" in result
    assert "authority.destination" in result


def test_batch_total_exposure_is_caught():
    obj = parse_object(
        {
            "kind": "batch",
            "items": [
                {
                    "kind": "eip3009",
                    "from": "0xagent",
                    "to": "0xmerchant",
                    "value": 6_000_000,
                    "asset": "USDC",
                    "validAfter": "2026-12-01T00:00:00Z",
                    "validBefore": "2026-12-20T00:00:00Z",
                    "nonce": "0x1",
                },
                {
                    "kind": "eip3009",
                    "from": "0xagent",
                    "to": "0xmerchant",
                    "value": 6_000_000,
                    "asset": "USDC",
                    "validAfter": "2026-12-01T00:00:00Z",
                    "validBefore": "2026-12-20T00:00:00Z",
                    "nonce": "0x2",
                },
            ],
        }
    )
    assert "authority.total" in codes(obj)


def _safe(nonce: str):
    return parse_object(
        {
            "kind": "eip3009",
            "from": "0xagent",
            "to": "0xmerchant",
            "value": 5_000_000,
            "asset": "USDC",
            "validAfter": "2026-12-01T00:00:00Z",
            "validBefore": "2026-12-20T00:00:00Z",
            "nonce": nonce,
        }
    )


def test_batch_within_budget_is_clean():
    assert check_batch([_safe("0x1"), _safe("0x2")], MANDATE) == []


def test_batch_nonce_replay_is_caught():
    result = {v.code for v in check_batch([_safe("0x1"), _safe("0x1")], MANDATE)}
    assert "authority.nonce.replay" in result


def test_batch_uses_and_budget_are_caught():
    objects = [_safe(f"0x{i}") for i in range(11)]
    result = {v.code for v in check_batch(objects, MANDATE)}
    assert "authority.uses" in result
    assert "authority.budget" in result


def test_unknown_destination_is_caught():
    obj = parse_object(
        {
            "kind": "eip3009",
            "from": "0xagent",
            "to": "0xelsewhere",
            "value": 5_000_000,
            "asset": "USDC",
            "validAfter": "2026-12-01T00:00:00Z",
            "validBefore": "2026-12-20T00:00:00Z",
            "nonce": "0x1",
        }
    )
    assert "authority.destination" in codes(obj)
