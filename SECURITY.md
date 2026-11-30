# Security policy

## Reporting

Do not open a public issue for a vulnerability. Use GitHub's private
vulnerability reporting (Security → Report a vulnerability) or email the
maintainer.

Include the object JSON, the mandate, and the expected versus actual closure.
A minimal fixture is the most useful thing you can send.

## In scope

- An effect that `effects_for` fails to include
- A containment check that lets an out-of-scope object through
- A parser that changes the meaning of an amount or a timestamp
- An x402 mismatch that is not reported
- A batch check that misses budget, uses, or nonce replay

## Out of scope

- Arbitrary calldata analysis. The tool says it does not do this.
- Signature verification. That belongs to mandate-spec.
- On-chain state, revocation, and token behavior.
- The `*` destination for Permit2 and approvals. That is the protocol.

## Design assumptions

- The mandate body has already been verified by the caller.
- Amounts are integer base units.
- One `batch` call represents one settlement session.
- A reusable effect is never bounded by a finite use count.
