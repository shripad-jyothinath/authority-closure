# authority-closure

A signature proves who signed. It does not prove what the signature can do.

This repo takes a payment object, lists every effect it permits, and checks
that list against a mandate. It does not ask "is the signature valid?" It asks
"if this object is used to the fullest extent it allows, can the money go
somewhere the mandate did not authorize?"

```
$ authority-closure scan corpus
case                      result codes
safe-eip3009.json         ok     -
x402-safe.json            ok     -
over-limit.json           ok     authority.amount
wrong-payee.json          ok     authority.destination
wrong-source.json         ok     authority.source
expired-window.json       ok     authority.window.end, authority.window.start
unlimited-approval.json   ok     authority.amount, authority.destination, authority.reuse, authority.unbounded, authority.window.end, authority.window.start
permit2-unbound.json      ok     authority.destination, authority.window.start
permit2-allowance.json    ok     authority.destination, authority.reuse, authority.window.start
x402-mismatch.json        ok     authority.destination, authority.mismatch
batch-split.json          ok     authority.total
zero-value.json           ok     authority.amount.zero

12/12 cases match the manifest
```

Every failing case above is a payment that a signature check would accept.

## The three results that matter

**1. Permit2 does not bind the destination.**

A Permit2 `SignatureTransfer` signs the token, the amount, the nonce, and the
deadline. The `to` address is chosen by the spender at settlement time. So a
permit that names a merchant in the UI can pay anyone. The closure says
`destination: "*"`, and the mandate check fails even when the amount is
perfectly in range.

**2. An ERC-20 approval has no expiry and no use count.**

`approve(spender, 2^256 - 1)` is a standing grant. It is reusable, unbounded,
and outlives every mandate that does not explicitly end before it. A gate that
only checks the amount on the day of the approval has not checked anything
about tomorrow.

**3. An x402 envelope can disagree with its own authorization.**

The outer object claims a resource, a `payTo`, and a price. The inner EIP-3009
authorization is what actually moves the money. If those two disagree, the
resource is not what gets paid for. That is the free-riding bug from
[arXiv:2605.30998](https://arxiv.org/abs/2605.30998), expressed as a closure
mismatch.

## Why this exists

The December 2026 SoK on agent-to-agent payments
([arXiv:2604.03733](https://arxiv.org/abs/2604.03733)) looked at six protocol
combinations and found that only **4 of 29 payment facts were bound** across
them. The rest were either unsigned, unverified, or assumed. That is the gap
this repo measures.

It is project 4 of a five-part ladder:

1. **agent-wallet-101**: a wallet with static limits.
2. **x402-replay-lab**: why a signed payment needs a nonce and an expiry.
3. **mandate-spec**: a language for what an agent may do.
4. **authority-closure** (this repo): what a payment object actually authorizes.
5. **mandate-firewall**: the pre-signature gate that ties it together.

The first three build up to the question. This one answers it for the object
types the rails actually use.

## What it checks

| Object | What the signature binds | What the closure adds |
|---|---|---|
| EIP-3009 `transferWithAuthorization` | payer, payee, value, window, nonce | one transfer, destination bound |
| Permit2 `SignatureTransfer` | owner, spender, token, amount, nonce, deadline | destination is `*`, chosen by the spender |
| Permit2 `AllowanceTransfer` | owner, spender, token, amount, expiration, nonce | reusable approval, destination is `*` |
| ERC-20 `approve` | owner, spender, amount | reusable, no expiry, often unbounded |
| x402 payment | outer claim plus inner authorization | mismatch between the two is a violation |
| batch | a list of the above | per-settlement total, not per object |

The check is containment. Every effect has to sit inside the mandate:

- source = mandate subject
- destination in the mandate audience (or `*` fails)
- asset and rail allowed
- amount ≤ per-transaction cap
- start ≥ mandate start, end ≤ mandate end
- not reusable, not unbounded
- one settlement's total exposure ≤ per-transaction cap

Anything outside is a violation with a stable code.

## Try it

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"

authority-closure scan corpus
authority-closure effects corpus/permit2-unbound.json
authority-closure check corpus/unlimited-approval.json --mandate corpus/mandate.json
```

`check` exits 1 when the object is out of scope, so it drops into a pre-sign
hook or a CI job without parsing output.

`batch` checks several objects as one session, which is where budget, use
count, and nonce replay show up:

```bash
authority-closure batch a.json b.json --mandate mandate.json
```

## Benchmarks

```bash
python -m authority_closure.bench 50000
# 50,000 checks in 0.162s  (307,703/s, 3.2 us each, 1 effect)
```

That is one core, pure Python, one effect per object. It is a throughput number,
not a claim about a production gate. The point is that closure is cheap enough
to run on every request, before the signature is even broadcast.

## Design

| File | What is in it |
|---|---|
| `parsers.py` | one parser per `kind`, unix or ISO times, integer amounts |
| `closure.py` | `effects_for`, the part that knows what each object permits |
| `check.py` | containment against a mandate, per object and per session |
| `effects.py` | `Effect` and `Violation` |
| `mandate_view.py` | the mandate fields this tool consumes |
| `corpus.py` | manifest-driven fixtures |
| `cli.py` | `effects`, `check`, `batch`, `scan`, `demo` |

No runtime dependencies. The mandate body is parsed locally so this tool can
check any implementation of the schema, not just the Python one.

## The corpus

`corpus/` has twelve fixtures and a manifest of expected codes. `scan` is a
self-test: it fails if a fixture produces a different set of violations than
the manifest says. Adding a case means adding the JSON and the expected codes.

The two clean cases are a direct EIP-3009 transfer and an x402 payment whose
inner authorization agrees with its outer claim. Everything else is a payment
that looks payable.

## What it does not do

- **Arbitrary calldata.** It understands the object types above, not a
  symbolic execution of an EVM transaction. A contract call with a hidden
  transfer path is out of scope. That is the next layer, and it is why the
  capstone pairs closure with a pre-sign simulation.
- **Signature verification.** That is
  [mandate-spec](https://github.com/shripad-jyothinath/mandate-spec)'s job.
  Verify first, then compute closure.
- **State.** Budget, use count, and nonce replay are checked within one
  `batch` call. There is no database. The capstone keeps the ledger.
- **Revocation.** An approval can be revoked on-chain; this tool does not read
  chain state.
- **Destination binding for Permit2.** It is not a bug in the tool. The
  protocol does not bind it. The correct output is `*`.

## Tests

```bash
pytest
```

Parsers, closure for every object type, every violation, x402 mismatch, batch
budget and replay, the full corpus against its manifest, and the CLI exit codes.

## License

Apache-2.0. See [LICENSE](LICENSE).
