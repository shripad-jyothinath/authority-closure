"""A rough throughput number, not a benchmark suite.

    python -m authority_closure.bench [iterations]
"""

from __future__ import annotations

import sys
import time
from datetime import datetime, timezone

from .check import check_object
from .closure import effects_for
from .mandate_view import MandateView
from .parsers import TransferAuthorization


def _fixtures():
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    end = datetime(2026, 12, 20, tzinfo=timezone.utc)
    obj = TransferAuthorization(
        payer="0xagent",
        payee="0xmerchant",
        value=5_000_000,
        asset="USDC",
        valid_after=start,
        valid_before=end,
        nonce="0x" + "a" * 64,
        chain_id=84532,
    )
    mandate = MandateView(
        mandate_id="urn:uuid:bench",
        subject="0xagent",
        audience=frozenset({"0xmerchant"}),
        asset="USDC",
        network="base-sepolia",
        per_tx=10_000_000,
        total=50_000_000,
        max_uses=5,
        valid_from=start,
        expires_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
        rails=frozenset({"x402", "eip3009", "permit2", "erc20-transfer"}),
    )
    return obj, mandate


def run(iterations: int = 50_000) -> dict:
    obj, mandate = _fixtures()

    for _ in range(1_000):
        check_object(obj, mandate)

    started = time.perf_counter()
    for _ in range(iterations):
        check_object(obj, mandate)
    elapsed = time.perf_counter() - started

    return {
        "iterations": iterations,
        "seconds": elapsed,
        "per_second": iterations / elapsed,
        "microseconds": elapsed / iterations * 1_000_000,
        "effects": len(effects_for(obj)),
    }


def main() -> int:
    iterations = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000
    result = run(iterations)
    print(
        f"{result['iterations']:,} checks in {result['seconds']:.3f}s  "
        f"({result['per_second']:,.0f}/s, {result['microseconds']:.1f} us each, "
        f"{result['effects']} effect)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
