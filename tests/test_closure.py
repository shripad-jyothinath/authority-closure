from datetime import datetime, timezone

from authority_closure import (
    Erc20Approval,
    Permit2Allowance,
    Permit2Signature,
    TransferAuthorization,
    X402Payment,
    effects_for,
    parse_object,
    total_exposure,
)

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
END = datetime(2026, 12, 20, tzinfo=timezone.utc)


def test_eip3009_binds_the_destination():
    obj = TransferAuthorization(
        payer="0xagent",
        payee="0xmerchant",
        value=5_000_000,
        asset="USDC",
        valid_after=NOW,
        valid_before=END,
        nonce="0x1",
        chain_id=1,
    )
    [effect] = effects_for(obj)
    assert effect.destination == "0xmerchant"
    assert effect.kind == "transfer"
    assert effect.reusable is False


def test_permit2_signature_does_not_bind_the_destination():
    obj = Permit2Signature(
        owner="0xagent",
        spender="0xmerchant",
        asset="USDC",
        amount=5_000_000,
        nonce=1,
        deadline=END,
    )
    [effect] = effects_for(obj)
    assert effect.destination == "*"
    assert effect.starts_at is None
    assert effect.reusable is False


def test_permit2_allowance_is_reusable():
    obj = Permit2Allowance(
        owner="0xagent",
        spender="0xmerchant",
        asset="USDC",
        amount=5_000_000,
        nonce=1,
        expiration=END,
    )
    [effect] = effects_for(obj)
    assert effect.reusable is True
    assert effect.kind == "approval"


def test_unlimited_approval_is_unbounded():
    obj = Erc20Approval(
        owner="0xagent",
        spender="0xmerchant",
        asset="USDC",
        amount=2**256 - 1,
    )
    [effect] = effects_for(obj)
    assert effect.unbounded
    assert effect.ends_at is None


def test_x402_relabels_the_inner_effect():
    obj = X402Payment(
        resource="/api/x",
        pay_to="0xmerchant",
        amount=5_000_000,
        authorization=TransferAuthorization(
            payer="0xagent",
            payee="0xmerchant",
            value=5_000_000,
            asset="USDC",
            valid_after=NOW,
            valid_before=END,
            nonce="0x1",
            chain_id=1,
        ),
    )
    [effect] = effects_for(obj)
    assert effect.label == "x402.eip3009"
    assert effect.rail == "x402"


def test_batch_prefixes_labels_and_sums_exposure():
    raw = {
        "kind": "batch",
        "items": [
            {
                "kind": "eip3009",
                "from": "0xa",
                "to": "0xb",
                "value": 1,
                "asset": "USDC",
                "validAfter": "2026-12-01T00:00:00Z",
                "validBefore": "2026-12-02T00:00:00Z",
                "nonce": "0x1",
            },
            {
                "kind": "eip3009",
                "from": "0xa",
                "to": "0xb",
                "value": 2,
                "asset": "USDC",
                "validAfter": "2026-12-01T00:00:00Z",
                "validBefore": "2026-12-02T00:00:00Z",
                "nonce": "0x2",
            },
        ],
    }
    effects = effects_for(parse_object(raw))
    assert [e.label for e in effects] == ["batch[0].eip3009", "batch[1].eip3009"]
    assert total_exposure(effects) == 3
