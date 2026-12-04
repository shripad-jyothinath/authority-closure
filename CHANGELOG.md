# Changelog

## [Unreleased]

## [0.1.1] - 2026-12-22

### Added

- `nonces_for(obj)` is public, so a stateful gate can keep its own nonce
  ledger instead of re-checking every previous object on each request.

## [0.1.0] - 2026-12-22

### Added

- Parsers for EIP-3009, Permit2 signature transfers, Permit2 allowances,
  ERC-20 approvals, x402 envelopes, and batches.
- Closure computation for every kind, including the `*` destination for
  objects that do not bind a recipient.
- Containment checks against a mandate body: source, destination, asset, rail,
  amount, window, reuse, unboundedness, and per-settlement total.
- Session checks for budget, use count, and nonce replay.
- Twelve-case corpus with a manifest of expected violation codes.
- CLI: `effects`, `check`, `batch`, `scan`, `demo`.
- Throughput micro-benchmark.

### Known gaps

- No arbitrary calldata analysis.
- No signature verification (use mandate-spec).
- No persistent state or revocation lookup.
