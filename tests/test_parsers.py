from datetime import datetime, timezone

import pytest

from authority_closure import parse_object
from authority_closure.parsers import ParseError


def test_iso_and_unix_times_are_equivalent():
    iso = parse_object(
        {
            "kind": "eip3009",
            "from": "0xa",
            "to": "0xb",
            "value": 1,
            "asset": "USDC",
            "validAfter": "2026-12-01T00:00:00Z",
            "validBefore": "2026-12-02T00:00:00Z",
            "nonce": "0x1",
        }
    )
    unix = parse_object(
        {
            "kind": "eip3009",
            "from": "0xa",
            "to": "0xb",
            "value": 1,
            "asset": "USDC",
            "validAfter": 1796083200,
            "validBefore": 1796169600,
            "nonce": "0x1",
        }
    )
    assert iso.valid_after == unix.valid_after
    assert iso.valid_before == unix.valid_before


def test_zero_valid_after_means_no_lower_bound():
    obj = parse_object(
        {
            "kind": "eip3009",
            "from": "0xa",
            "to": "0xb",
            "value": 1,
            "asset": "USDC",
            "validAfter": 0,
            "validBefore": "2026-12-02T00:00:00Z",
            "nonce": "0x1",
        }
    )
    assert obj.valid_after is None


def test_unlimited_approval_becomes_max_uint256():
    obj = parse_object(
        {
            "kind": "erc20-approve",
            "owner": "0xa",
            "spender": "0xb",
            "asset": "USDC",
            "amount": "unlimited",
        }
    )
    assert obj.amount == 2**256 - 1


def test_unlimited_is_only_valid_for_approvals():
    with pytest.raises(ParseError):
        parse_object(
            {
                "kind": "permit2-signature",
                "owner": "0xa",
                "spender": "0xb",
                "asset": "USDC",
                "amount": "unlimited",
                "nonce": 1,
                "deadline": "2026-12-02T00:00:00Z",
            }
        )


def test_negative_amount_is_rejected():
    with pytest.raises(ParseError):
        parse_object(
            {
                "kind": "eip3009",
                "from": "0xa",
                "to": "0xb",
                "value": -1,
                "asset": "USDC",
                "validAfter": 0,
                "validBefore": "2026-12-02T00:00:00Z",
                "nonce": "0x1",
            }
        )


def test_naive_time_is_rejected():
    with pytest.raises(ParseError):
        parse_object(
            {
                "kind": "eip3009",
                "from": "0xa",
                "to": "0xb",
                "value": 1,
                "asset": "USDC",
                "validAfter": "2026-12-01T00:00:00",
                "validBefore": "2026-12-02T00:00:00Z",
                "nonce": "0x1",
            }
        )


def test_unknown_kind_is_rejected():
    with pytest.raises(ParseError) as exc:
        parse_object({"kind": "carrier-pigeon"})
    assert exc.value.code == "object.kind"


def test_x402_parses_the_inner_authorization():
    obj = parse_object(
        {
            "kind": "x402",
            "resource": "/api/x",
            "payTo": "0xb",
            "amount": 5,
            "authorization": {
                "kind": "eip3009",
                "from": "0xa",
                "to": "0xb",
                "value": 5,
                "asset": "USDC",
                "validAfter": "2026-12-01T00:00:00Z",
                "validBefore": "2026-12-02T00:00:00Z",
                "nonce": "0x1",
            },
        }
    )
    assert obj.authorization.payee == "0xb"
    assert obj.resource == "/api/x"
