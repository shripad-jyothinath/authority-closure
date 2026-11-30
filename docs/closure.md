# Closure, formally

This is the definition the code implements. It is short on purpose.

## 1. Objects and effects

A payment object `O` is one of the parsed kinds: EIP-3009, Permit2 signature,
Permit2 allowance, ERC-20 approval, x402 envelope, or a batch of those.

An **effect** is a tuple:

```
(label, kind, source, destination, asset, amount, start, end, reusable, rail)
```

`kind` is `transfer` or `approval`. A transfer moves funds when the object is
settled. An approval gives someone else the ability to transfer later.

The **closure** `C(O)` is the set of effects the object permits if used to the
fullest extent of its terms. It is not the set of effects that will happen. It
is the set that can happen.

## 2. The rules

| Object | Effect | Destination | Reusable |
|---|---|---|---|
| EIP-3009 | transfer, amount = `value` | `to` (signed) | no |
| Permit2 signature | transfer, amount = `amount` | `*` (spender chooses) | no |
| Permit2 allowance | approval, amount = `amount` | `*` (spender chooses) | yes |
| ERC-20 approve | approval, amount = `amount` | `*` (spender chooses) | yes |
| x402 | the inner EIP-3009 effect, rail = `x402` | `to` (signed) | no |
| batch | union of item closures, labels prefixed | per item | per item |

Why `*` for Permit2 and approvals: the signed message authorizes a spender to
move funds. It does not authorize a recipient. The recipient is an argument to
the settlement call, supplied later. A closure that pretends otherwise is
describing the UI, not the protocol.

## 3. Containment

A mandate `M` covers an object `O` iff every effect in `C(O)` satisfies:

```
effect.source       == M.subject
effect.destination  in M.audience
effect.asset        == M.asset
effect.rail         in M.rails
effect.amount       <= M.per_tx
effect.start        >= M.valid_from      (or absent -> fail)
effect.end          <= M.expires_at      (or absent -> fail)
effect.reusable     == false
effect.amount       <  2^255
```

and the sum of all effect amounts in one settlement is `<= M.per_tx`.

If any clause fails, the object is out of scope. A valid signature does not
change that. The signature is evidence about who authorized the object; the
closure is evidence about what the object authorizes.

## 4. Session checks

`check_batch` applies containment to each object, then adds three checks that
need memory:

```
sum(exposure)   <= M.total
len(objects)    <= M.max_uses
nonces          are unique
```

The budget check sums the *maximum* exposure of each object, not the amount
actually settled. That is deliberate: a gate that has not seen settlement yet
cannot know the final amount, and the safe direction is to assume the maximum.

## 5. Why the x402 mismatch is separate

For an x402 payment, the outer object is a claim about a resource and a price.
The inner authorization is the mechanism. Containment of the inner effect does
not prove the outer claim: the inner authorization can pay the right amount to
the right address while the resource being unlocked is a different one.

So x402 gets two extra equalities:

```
outer.payTo   == inner.to
outer.amount  == inner.value
```

Those are the two facts the free-riding paper found unbound in practice. Here
they are explicit.

## 6. What this model leaves out

- **Calldata.** An EVM call can move funds through a contract without naming a
  recipient in the signed object. This model does not symbolically execute
  calldata.
- **Token behavior.** Fee-on-transfer tokens, rebasing tokens, and hooks change
  the amount that arrives. The model assumes the asset transfers exactly the
  stated amount.
- **Time of settlement.** Containment is about the object's window. Liveness
  (`now` inside the window) is a gate concern, not a closure concern.
- **Revocation.** An approval may have been revoked on-chain. The model does
  not read state.

Those are boundaries, not oversights. Each one is a place where a production
gate needs a second source of truth.

## 7. References

- SoK: agent-to-agent payments, arXiv:2604.03733 (the 4-of-29 binding result)
- x402 free-riding, arXiv:2605.30998
- Five attacks on x402, arXiv:2605.11781
- EIP-3009, `transferWithAuthorization`
- Permit2, Uniswap Labs
