# Regulator review gate fixes — 2026-12-11

Scope: gate/tests only; no PCB or ledger artifacts changed. No commit/push performed.

Freshness before source inspection (`git fetch origin --quiet` succeeded):

```
branch: pr/regulator-pad-map-gate-land
HEAD: 454e6dc4a4c825b97b270702ce42b438a51f3bfb
origin/master: 9f188efb90b226ffcf517cd0eeab99c86cf11ec1
HEAD...origin/master: 1 0
```

## Decisions

- Ledger keys must be a subset of the fixed `BOARDS_OF_RECORD`, including keys not selected for this run. Unknown keys fail before suppression. No production scope-override option was added. The test-only subprocess shim accepts an explicitly supplied fixture record list, independent of ledger contents; commit integration fixtures use real record paths.
- A record board without U_REG fails, with a STALE diagnostic if it still has an entry. Unrelated boards without U_REG remain not applicable. Missing files still refuse with rc=2.
- C8 checks every record individually: remaining ledger entries require a measured defect, deleted entries require compliance. C9 requires exactly the remaining KNOWN results and repaired PASS results. C2 remains a permanent synthetic defect control; CI no longer requires defects to survive forever.

## Executed RED/GREEN evidence

All commands run from the worktree using `python3 -m pytest`.

1. `tests/test_regulator_pad_map.py -k c13 -q` before scope enforcement:
   **2 failed, 12 deselected, 1 warning in 1.21s**. Both expected rc=1 but got rc=0: unaudited fourth key printed WARN; audited fourth key printed KNOWN. After enforcement and explicit fixture scoping, full file: **14 passed, 1 warning in 5.94s**.
2. `tests/test_regulator_pad_map.py -k c14 -q` before required-U_REG enforcement:
   **2 failed, 14 deselected, 1 warning in 1.30s**. Both ledgered and unledgered record-board deletions printed n/a and returned 0. After enforcement, full file: **16 passed, 1 warning in 6.60s**.
3. `tests/test_regulator_pad_map.py -k c15 -q` before C8/C9 repair acceptance:
   **2 failed, 16 deselected, 1 warning in 1.25s**. One repaired board failed C8's 3-failure requirement; three repaired boards failed its rc=1 requirement. After fixing C8 alone, rerun: **2 failed, 16 deselected, 1 warning in 5.06s**, now both at C9's hardcoded 3 KNOWN requirement (actual 2 and 0). After C9 fix, combined pad-map and active-commit suites: **34 passed, 1 warning in 37.16s**.
4. Final `tests/test_regulator_pad_map.py -q --junitxml="$TMPDIR/regulator-review.xml"`:
   **18 passed, 1 warning in 16.17s**. Parsed JUnit assertion: **18 controls, 0 skipped**. CI and roadmap counts updated to 18.
5. `python3 tracker/hardware/regulator_pad_map.py --all`: rc=0, three KNOWN results, each explicitly NOT order-ready. `git diff --check`: rc=0.

The warning is KiCad's existing SWIG interface deprecation. The direct audit also emits KiCad duplicate image-handler debug messages. These are not test skips or failures. This verifies pad-map policy only, not routing, ERC/DRC, or order readiness.
