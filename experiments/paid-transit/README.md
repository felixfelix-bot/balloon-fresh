# Paid-transit arithmetic experiment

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
PYTHONPATH=experiments/paid-transit COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage run --branch --source=quotes -m unittest discover -s experiments/paid-transit
COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage report --fail-under=80
```

Four test methods exercise 1/3/5-hop paths, mesh-only/exit variants, zero costs,
invalid values, arbitrary-size amounts and unchanged input. They assert each hop's
balance and end-to-end arithmetic conservation. No stochastic loss model is used.

## Continuous integration

`.github/workflows/paid-transit.yml` runs these scoped tests on relevant pull
requests targeting master and pushes to master. It uses Python 3.11 and pinned
coverage 7.6.1, with an 80% minimum. This validates arithmetic only, not payment
settlement or radio integration. A missing workflow run is not passing evidence.

## What this does not settle

Conservation of quoted values does not prove a packet was delivered, payment was
collected, or an upstream provider was paid. No Cashu proofs are represented or
reused. Billable units, retry/duplicate charging, expiry/repricing consent, credit
risk, reverse traffic, reboot durability and refunds remain subsequent experiments
and policy choices. No result here demonstrates atomic payment-for-delivery.

Next: explicit quote identity/expiry and consent tests; bounded prepaid ledgers;
loss/retry/reverse-direction scenarios; then integration with actual FIPS and Cashu
in isolated test venues. Hardware readiness requires hardware tests separately.
