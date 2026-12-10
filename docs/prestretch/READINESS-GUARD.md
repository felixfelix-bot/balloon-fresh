# Pre-stretch declaration enforcement (PR806)

## Status contract and scope

`actuation-status.json` is the explicit machine-readable actuation/release
claim for this scope. Version 1 defaults to `not_ready`, with `safe_to_arm: false`.
No existing qualification record is promoted. This contract does not certify
combined-board readiness or supersede ADR088/151/156.

```
python3 scripts/check_prestretch_readiness.py
python3 scripts/check_prestretch_readiness.py --require-ready
```

The first command validates an honest declaration: exit 0 means **not ready**,
not approval. The second is the explicit release invocation: it returns 1 on
the actual pressure-only core (0/7 roles). Both require the status AND a readable
netlist; missing/malformed inputs return 2. `ready` declarations fail on missing
roles, and even structural presence cannot authorize readiness: v1 has no
qualification-evidence contract, so such claims remain blocked. `safe_to_arm`
can only be false. Unknown fields, versions and statuses refuse.

## Actual enforcement

The active `.githooks/pre-commit` invokes `pre-commit-prestretch.py` before the
legacy fab override. Install the repository hook with
`git config core.hooksPath .githooks` (already active in the task worktree).
Relevant staged status/docs, pressure-core artifacts, checker/tests and hook
changes trigger validation. The checker, status and netlist are extracted from
the **index**, including deletions; a good worktree cannot rescue a bad staged
claim or malformed netlist. Valid pressure-only changes remain accepted while
explicitly not-ready. No bypass flag is added.

The independent `prestretch-readiness` CI job validates the actual declaration
and runs all 21 cases from the presence/readiness suites, checking the JUnit
count and forbidding skipped cases. It has no continue-on-error or path filter.
Repository branch-protection policy is administered separately; a blocking job
is not a claim that GitHub has marked it required.

## RED / GREEN evidence

Before wiring: `test_staged_ready_worktree_not_ready_refused` failed because the
real normal `git commit` **succeeded** with a staged ready claim and not-ready
working copy. After wiring: the same commit is rejected for absent structure.
The fixture bootstraps once without hooks; all tested commits use the actual
shipped hook. The fixture sets the legacy fab override specifically to prove
that it cannot bypass this new guard. No gate or validator is stubbed.

Also exercised: accepted not-ready/status and pressure-only artifact commits;
missing indexed status/netlist/both checkers despite present working copies;
staged malformed artifact/worktree-good; invalid schema/arm flags; explicit
release failure on the real core; synthetic structural presence still denied
release. The synthetic topology is never a release record or hardware approval.

## Executed verification

- Presence + readiness suites: **21 passed**, 28 subtests; JUnit count 21,
  zero skips. Existing staged regulator suite included: **37 passed** total.
- Optimized (`python3 -O`) original presence suite: **7 passed**.
- `make test-unit`: **94 passed**.
- Full CI-command Python suite: **1157 passed, 57 skipped, 4 failed** under
  the Hermes Python, whose subprocesses cannot import `pcbnew`. The four
  failures were the existing PCB review/RF/RP2040 controls; rerunning their
  four files with `/usr/bin/python3` (native KiCad bindings) gave **14 passed**.
  This is not a full-suite-green claim. Full-suite generated SVG/netlist
  side effects were restored; no hardware diff retained.
- Fresh-context read-only reviewer: APPROVED, no blockers; serving model
  `tier/worker-heavy`, family unverified, not independent electrical signoff.

## What this does not prove

This gate checks the explicit JSON claim and XML structure, not arbitrary prose,
fresh schematic-to-netlist equivalence, physical wiring, load ratings, cutoff
independence, passive relief, firmware interlocks or safe-to-arm. Pressure-only
artifacts intentionally remain pressure-only. No hardware files or AGENTS were
changed. A future real design needs reviewed qualification requirements and
artifact provenance before this contract can ever accept readiness.

## DECISIONS

- Keep pressure-only work valid using an explicit not-ready contract rather than
  making missing actuator roles a universal repository failure.
- Refuse all readiness in version 1 rather than inventing approval evidence.
- Enforce staged bytes and run real commit controls, not standalone-script-only
  tests. CI checks the declaration separately so the guard cannot be a silent
  no-op when no paths are staged.
