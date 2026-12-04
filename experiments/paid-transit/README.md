# Paid-transit experiments

This standalone Python experiment evaluates recursive **inclusive** quotes.
It is not a wallet, invoice, payment channel, route selector or delivery proof.
It changes no firmware and moves no money. Tariffs are illustrative integer units.

For costs `[2,3,1]`, the returned `(quote, retained, downstream)` rows are
`[(6,2,4),(4,3,1),(1,1,0)]`. The user pays 6, not 6+4+1. A retains 2 and pays
B 4; B retains 3 and pays C 1. An optional terminal exit fee is propagated once
through each inclusive quote; it is not multiplied by hop count. Mesh-only routes
use zero exit fee. Zero transport costs are allowed; negative/fractional/bool costs
are rejected. Arbitrary-size Python integers avoid rounding and overflow here.

## Reproduce

From repository root:

```
PYTHONPATH=experiments/paid-transit COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage run --branch --source=quotes,consent -m unittest discover -s experiments/paid-transit
COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage report --fail-under=80
```

Four test methods exercise 1/3/5-hop paths, mesh-only/exit variants, zero costs,
invalid values, arbitrary-size amounts and unchanged input. They assert each hop's
balance and end-to-end arithmetic conservation. No stochastic loss model is used.

## Continuous integration

`.github/workflows/paid-transit.yml` runs these scoped tests on relevant pull
requests targeting master and pushes to master. It uses Python 3.11 and pinned
coverage 7.6.1, with an 80% minimum over both production modules (`quotes` and
`consent`), excluding tests. This validates arithmetic and local consent rules,
not settlement or radio integration. A missing workflow run is not passing evidence.

## Candidate expiry/repricing consent API

`consent.py` is independent of the unchanged `quotes.py` arithmetic. This is an
experimental local API, **not a normative protocol specification**:

```python
from consent import Quote, accept, authorize

clock = lambda: 90  # injected integer ticks, same domain as expiry
quote = Quote('q1', 'exit-a', 'outbound', total=6, expiry=100)
accepted = accept(quote, budget=10, clock=clock)  # explicit user action
assert authorize(quote, accepted, clock=clock) == 6
```

Both values are frozen dataclasses with immutable scalar quote fields. Accepting
and authorizing reject at `now >= expiry`, sampling the supplied clock once per
call. Totals, budgets, expiry and clock readings are nonnegative exact integers
(no bools or fractional units). IDs, destinations and directions are nonempty
opaque strings; this does not define a wire direction enum or routing scheme.

Acceptance binds **all** quote fields. A new ID, destination, direction, total
(increase OR decrease), or expiry needs a fresh explicit `accept` call. Budget
headroom never permits a surcharge. An equal-value copy remains the same quote.
A renewed quote cannot revive old acceptance. Nine new tests cover these rules,
boundary times, validation, budget rejection and frozen values.

### Trade-offs and undecided questions

- Exact binding favors predictable consent over convenience: even a price drop
  or expiry extension requires reconfirmation. Automatic lower-price acceptance
  is deliberately not implemented; UX/policy remains open.
- The budget is a ceiling for this quote, not an aggregate balance. Authorization
  is a pure check, repeatable without debit; it provides no replay prevention,
  single-use guarantee, reservation, or atomic check-and-settlement operation.
- These are trusted in-process records, not signed capabilities or proof of human
  consent. Constructor access is not an authentication boundary. ID uniqueness,
  issuer authentication, serialization and tamper resistance remain undecided.
- Clock units/epoch, monotonic versus wall time, skew, reboot behavior and expiry
  during settlement remain undecided. The caller must supply a coherent clock;
  there is no hidden real-time or networking dependency.
- No direction-specific pricing, cancellation/revocation, persisted acceptance,
  Cashu/FIPS integration, real funds, or delivery claims are included.

## What this does not settle

Conservation of quoted values does not prove a packet was delivered, payment was
collected, or an upstream provider was paid. No Cashu proofs are represented or
reused. Billable units, retry/duplicate charging, distributed expiry/consent, credit
risk, reverse traffic, reboot durability and refunds remain subsequent experiments
and policy choices. No result here demonstrates atomic payment-for-delivery.

Next: bounded prepaid ledgers;
loss/retry/reverse-direction scenarios; then integration with actual FIPS and Cashu
in isolated test venues. Hardware readiness requires hardware tests separately.
