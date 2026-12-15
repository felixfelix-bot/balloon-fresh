# Paid-transit arithmetic experiment report

## Credit-exposure model milestone (2026-12-15)

Base/default verified live: `origin/master` at
`839129f0dcb65d49e2554894580f00cb7ac037be`, fresh worktree ahead/behind `0 0`.
No equivalent open credit/paid/transit PR found. Existing quote arithmetic and
integer validation reused; existing SQLite debit does not represent credit debts.

Observed RED before source existed: targeted unittest discovery exited 1 with
one import error, `ModuleNotFoundError: credit_exposure`. Then all **83 scoped
paid-transit tests passed**, including **six new methods**. The boundary test
covers **48 scenarios** (24 permanent stops, 24 simulated crash/replay cases).
Branch-inclusive coverage: **99%**, 351 statements / 142 branches, one missed
statement and one partial branch (CLI entry). New module alone: **99%**, 97
statements / 56 branches. Separate CLI smoke parsed 48 JSON rows; all stopped
states conserved 80 credits. `git diff --check` passed. Commands are in README.

Review: fresh-context delegate returned APPROVED with one low test-coverage
finding, addressed by a supplemental multiple-outstanding-neighbor test. That
test passes for all three directed neighbors and requires the credit-limit error,
not an upstream-order error. Reviewer metadata is `tier/delegation`; cross-family
identity is **not verified**. Author-side review only, not independent maintainer
approval. Cross-family review remains outstanding; this is a draft handoff.

For the fixture, prefunded provider exposure remains zero (payer escrow remains
at risk); bounded-credit peak receivables are A=6, B=4, C=1, P=0. All recovered
states deliver seven modeled final-hop bytes, balances `[14,22,23,21]`, outstanding
`[0,0,0]`. Same-ID replays move no funds; new crossing IDs are billed again.
Aggregate-limit tests admit two unsettled crossings then reject a third on each
edge, and admit it after settlement releases headroom. This is finite test
coverage plus an explicit guard, not a formal proof for adversarial mutations.

Limits: snapshot/replay of indivisible model transitions only, no real process
crash or persistence for this module; no failures inside operations, distributed
atomicity, Cashu, network, hardware, real payments, refunds, unique-payload proof,
concurrency, or consent/byte-grain integration. No repository-wide test run or
remote CI success claimed. Policy is not selected. No firmware changes or merge.
Publication evidence: implementation/test SHA
`ab2f6b26033daf094973dae4beefcbd4c06eb0bd`, verified equal to remote branch.
Draft PR: https://github.com/felixfelix-bot/balloon-fresh/pull/830 targeting `master`.
Atomic push exited 0; push hooks additionally reported 59/59 simulation regression
checks and 16/16 simulation criteria. This documentation follow-up does not alter
that tested source. No merge performed.


## Durable offline ledger milestone (2026-12-04)

Draft PR: https://github.com/felixfelix-bot/balloon-fresh/pull/678
Base: `91376acf` (merged #677). No old production module changed.

Observed RED before implementation: five new contract tests failed with
`AssertionError: unexpectedly None : SQLite ledger implementation is missing`.
The process suite was also executed before implementation and failed for that
same missing-feature assertion. Two later hook-exception regression tests were
added against the working implementation; these are supplementary, not RED evidence.

Current local reproduction: use the README commands including
`--source=quotes,consent,ledger,durable_ledger`. Result: **30 tests OK**, **100%**
branch-inclusive coverage (145 statements, 44 branches; zero missed/partial).
`compileall` and `git diff --check` passed. Coverage excludes spawned-process
execution; the parent-process tests independently cover all production lines.

Three process tests use real files and spawn: kill before commit rolls back debit
and receipt; kill after commit before response preserves a replayable historical
receipt; a paused writer forces a bounded lock timeout followed by safe retry.
All waits are bounded pipe/join operations, not sleeps. Read-only delegated review
reported no concrete defects; this is not independently verified cross-family review.

DECISIONS: BEGIN IMMEDIATE rather than read-then-write serializes balance and ID
checks. Decimal TEXT rather than SQLite INTEGER preserves prior arbitrary-size
amounts. Per-operation connections avoid shared connection state. SQLite FULL
synchronization requests storage flushing, but **process kill is not power-loss
proof**. See README for trusted-filesystem assumptions and unsupported failures.

No payments, Cashu, authentication, RF, deployment, repository-wide regression,
or physical power-loss testing occurred. This remains an experimental draft,
not merge approval. Historical arithmetic-only evidence follows unchanged.


## Scope and authorization

The operator authorized this small standalone implementation and draft publication.
It computes recursive inclusive quotes in illustrative integer units, with an
optional exit fee. This is mock arithmetic, NOT Cashu settlement, real FIPS,
packet delivery, hardware readiness, or completion of the balloon checklist.
No firmware or production payment path is changed.

## Executed evidence (2026-12-04)

From the repository root:

```sh
PYTHONPATH=experiments/paid-transit COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage run --branch --source=quotes -m unittest discover -s experiments/paid-transit
COVERAGE_FILE=experiments/paid-transit/.coverage python3 -m coverage report --fail-under=80
```

Both commands exited 0 in the recovery run. Unittest ran 4 test methods in
0.001s: OK. Coverage reported quotes.py: 12 statements, 0 missed, 6 branches,
0 partial branches, 100%; the 80% threshold passed. Coverage is confined to this
small arithmetic module, not the repository or integrations.

Tests exercise 1/3/5-hop paths, zero costs, mesh-only versus optional exit fee,
recursive [2,3,1] quotes, invalid values, arbitrary-size integers and unchanged
input. Assertions check per-hop balance and arithmetic conservation.

The parent reported an earlier RED ModuleNotFoundError before quotes.py existed;
that historical RED was not independently replayed during ship-only recovery.
The current GREEN and coverage were independently rerun.

## Missing gates / remaining work

- Parent/independent code review is pending; this is a draft, not merge-ready.
- No real Cashu mint, distinct-neighbor payment proofs, settlement or FIPS run.
- No delivery accounting, retries/duplicates, consent/expiry/repricing, bounded
  credit/loss, reverse traffic, reboot durability or refund integration.
- No repository-wide regression suite, hardware tests, radio/legal validation,
  or deployment was performed.
- All 20 source checklist items and five planned illustrations remain pending;
  the copied inventory preserves source wording and dependencies. Its historical
  inventory-only authorization is superseded only for this arithmetic slice.

No new model features were added during recovery. README reproduction commands
were corrected, caches ignored locally, and inventory/report added in scope.
