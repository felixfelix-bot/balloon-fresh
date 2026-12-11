# Baseline — v2 MCU/radio pin-map hook + CI wiring

> **READ THE CORRECTION SECTION BELOW BEFORE USING SECTIONS 1-2.** The first baseline
> was taken under the Hermes venv interpreter (3.11.15, no `pcbnew`). Under
> `/usr/bin/python3` (3.12.3, pcbnew 9.0.9 — the interpreter the hooks and CI use) the
> same full suite is **1230 passed, 33 skipped, 0 failed**. There are no pre-existing
> repo failures. The original numbers are kept, labelled, as the record of that mistake.

Measured on a **fresh pristine worktree** at the branch's merge base, before any file of
this change existed. Purpose: know which failures are pre-existing so the new gate's
wiring is never blamed for them, and so a "green" claim here means something.

## Environment (recorded, not assumed)

- Pristine worktree: `/home/c08r4d0r/.tmp/pinmap-pristine-baseline`, detached at
  `7ead1e2e135d3568e8ddfeea785ba806cfaef75a` — the same commit `pr/base-v2-pinmap-fix`
  starts from (`git rev-parse HEAD` in both trees agrees).
- **First run (superseded):** `python3 -V` → `Python 3.11.15` (Hermes venv);
  `python3 -c 'import pcbnew'` → `ModuleNotFoundError`. This interpreter has no KiCad
  bindings, so every pcbnew-dependent check reported REFUSED. That is an interpreter
  artifact, not the repo's state — see the CORRECTION section.
- **Authoritative run:** `/usr/bin/python3` → `Python 3.12.3`,
  `pcbnew.Version()` → `9.0.9`. This is the interpreter `.githooks/pre-commit` and the
  CI pcb-pipeline job use. All final numbers below come from it.

## Suite inventory inspected

`pytest.ini` sets `testpaths = tracker/hardware`, so the CI-relevant suites are:

- `tests/` — 1,253 collected with the CI ignore list (below).
- `tracker/hardware/base_station/` — 8 modules. **Two of them are bare scripts**, not
  pytest modules: `test_netlist_implements_spec.py` and `test_spec_transcription.py`
  call `sys.exit()` at import. Collecting the directory under pytest dies with
  `INTERNALERROR ... SystemExit: 0` before a single test runs (measured: exit after
  0.19 s). They must be invoked as programs. This is why the base-station baseline
  below is a named module list.
- Hook-side suites that exercise the real commit entrypoint:
  `tests/test_regulator_active_commit.py`, `tests/test_power_budget_active_commit.py`,
  `tests/test_prestretch_readiness.py`, `tests/test_rf_active_commit.py`.

## Baseline results (pristine tree, commands verbatim)

1. Full host suite, excluding the jobs that need native KiCad (same exclusions
   `.github/workflows/test.yml` uses for its non-KiCad job, plus the THT file it also
   excludes there):

   ```
   python3 -m pytest tests/ -q --tb=short \
     --ignore=tests/test_pcb_pipeline_gates.py \
     --ignore=tests/test_wing_order_export.py \
     --ignore=tests/test_tht_solder_access.py \
     --durations=15 --junitxml=$TMPDIR/pinmap-baseline-full.xml
   ```

   Result: **1192 passed, 4 failed, 57 skipped, 28 subtests passed in 507.02 s**
   (JUnit XML: 1253 testcases, 57 skipped, 4 failed, 0 errors).

2. Pre-existing failures — all four are the *same* cause: the host has no `pcbnew`.

   - `tests/test_pr673_review_fixes.py::test_blocked_readiness_does_not_emit_bare_result_pass`
     → `REFUSED: pcbnew unavailable ...`, expected `ASSEMBLY EVIDENCE: BLOCKED`.
   - `tests/test_rf_port_gate.py::test_rf_port_gate_controls`
     → C1/C2/C3 all `REFUSED: pcbnew is not importable`.
   - `tests/test_rp2040_identity.py::test_esp32_is_refused_before_rp2040_pin_checks`
     → `REFUSED: pcbnew is not importable`.
   - `tests/test_rp2040_pad_gate.py::test_rp2040_pad_gate_controls` → same refusal.

   The 57 skips are the `importorskip("pcbnew")` / hardware-gated modules
   (8 `test_lora1280_footprint`, 7 `test_v10_connectivity`, 6 `test_adr137_no_board_rf`,
   6 `test_bootstrap_fips`, 6 `tests/src/test_rp2040_speed`, 5 `test_board_lock`, …).

3. Base-station modules as pytest (the two script-style modules excluded):

   ```
   python3 -m pytest tracker/hardware/base_station/test_5v_supply.py \
     test_mcu_supply.py test_native_schematic.py test_regulator_pinmap.py \
     test_regulator_pinmap_v2.py test_rp2040_pinmap.py -q
   ```

   Result: **47 passed, 37 subtests passed in 6.51 s** (the same directory also
   generates `docs/boards/*.svg` as a side effect of `test_native_schematic.py`; those
   worktree edits are not part of this change and were restored).

4. The two script-style modules run directly:

   - `python3 tracker/hardware/base_station/test_netlist_implements_spec.py` → **rc 0**,
     `RESULT: 25/25 checks pass`.
   - `python3 tracker/hardware/base_station/test_spec_transcription.py` → **rc 1**,
     pre-existing and environmental: it hardcodes
     `/home/c08r4d0r/worktrees/v9-route/tracker/hardware/base_station/spec.json`, a
     directory that does not exist on this host, so it dies in
     `FileNotFoundError` at import. Not caused by, and not fixable by, this change.

5. The regulator/diode commit-path controls this change sits next to:

   ```
   python3 -m pytest tracker/hardware/base_station/test_regulator_pinmap_v2.py \
     tests/test_netlist_v2_contract.py tests/test_base_station_v2_drev.py \
     tests/test_regulator_active_commit.py tests/test_base_station_power_budget.py \
     tests/test_power_budget_active_commit.py -q
   ```

   Result: **66 passed in 20.30 s**.

## Baseline for the new work (RED, observed)

`tracker/hardware/netlist_pad_map.py` and `tests/test_netlist_pad_map.py` do not exist
on this branch (gate/generator ownership is elsewhere). RED was captured in two steps,
in this order:

1. **Wiring absent.** With the pristine hook and workflow, both static controls failed:
   `AssertionError: hook does not invoke the netlist pad-map hook` and
   `AssertionError: CI never invokes the netlist pad-map gate`. They pass only after the
   hook line and the CI step exist. (Stash-RED with the two edits removed, then restored.)
2. **Behavioural controls.** With the wiring present but the gate missing, the commit
   controls fail — there is no real gate to run and the fixture refuses to stub one.

Two findings from that RED, both kept in the code as comments:

- **A fail-closed hook broke three existing controls.** An early version refused every
  netlist commit because the gate was absent, which turned
  `test_regulator_active_commit.py::test_generator_commit_uses_index[False-True]` and two
  `test_diode_staged_snapshot` cases red (measured: 3 failed, 31 passed). Adding a gate
  must not brick the commit path for work unrelated to it. The hook therefore only runs
  when a TRIGGER path is in the index (the netlist, the gate, its generator, the hook
  itself, its test), so unrelated commits are untouched — and when it does run without a
  gate in the index it REFUSES. An intermediate "NOT WIRED YET, continue" branch was
  tried and removed: a gate that stands down for its own absence is a one-file bypass
  (delete the validator, commit lands), and skipping was indistinguishable from passing.
  Final behaviour, both states, is asserted by
  `tests/test_netlist_pad_map_active_commit.py`.
- **CI must not print a green tick while exiting early.** An early workflow step did
  `exit 0` when the gate file was absent. That branch is gone: CI `test -f "$GATE"` and
  fails closed. The JUnit assertion additionally rejects `skipped`, because a skip here
  means the commit controls did not execute.

## CORRECTION — the baseline interpreter was wrong (measured after the first run)

The first baseline used the Hermes venv's `python3` (3.11.15), which has **no `pcbnew`**.
The repository's own AGENTS.md names the working invocation, and this host confirms it:

```
/usr/bin/python3 -c 'import pcbnew; print(pcbnew.Version())'   -> 9.0.9
/usr/bin/python3 -V                                           -> Python 3.12.3
```

Re-running the **same** full suite with `/usr/bin/python3` (fresh pristine worktree,
same commit, same exclusions):

**1230 passed, 33 skipped, 28 subtests passed in 691.22 s — zero failures.**

So the "4 pre-existing failures" recorded above are **not** pre-existing repo defects.
They are **interpreter artifacts**: every one of them was a REFUSED "pcbnew is not
importable" path in a suite that needs KiCad. Sections 1 and 2 above are superseded by
this; the numbers are kept because the mistake itself is the lesson:

- The gate scripts and CI use `/usr/bin/python3` (see `.githooks/pre-commit` and the
  `pcbnew`-bearing CI job), so an interpreter choice is part of the test environment,
  not a detail. A "pre-existing failure" claim is only meaningful in the interpreter the
  gate actually runs under.
- A skipped/failed `pcbnew` import produces a **plausible-looking dependency failure**.
  It is indistinguishable from a real one unless the interpreter is checked first.
- `python3 -m pytest` (venv) and `/usr/bin/python3 -m pytest` are different test suites
  on this host, with different verdicts. Say which one produced a number.

Sections 3, 4 and 5 above are unaffected (they need no `pcbnew`).

## Post-change results — final, under `/usr/bin/python3`

Gate present (it landed from its owning change during this work; the copy used here is
byte-identical to `balloon-lr2021-pinmap-fix:tracker/hardware/netlist_pad_map.py`):

- `tests/test_netlist_pad_map_active_commit.py` → **8 passed in 14.09 s**. Includes
  `test_real_staged_v2_netlist_verdict_agrees_with_the_entrypoint`, which stages the REAL
  `base_station_v2.net` and requires the commit verdict to equal the gate's own, and
  `test_gate_missing_from_the_tree_fails_closed`, which deletes the validator from the
  index and requires the commit to be REFUSED (not passed).
- `tests/test_netlist_pad_map_active_commit.py + test_regulator_active_commit.py` →
  **24 passed in 31.36 s** (re-measured after the gate and its repairs landed).
- Wider commit-path selection (`-k "active_commit or prestretch or regulator_pad_map or
  netlist"`, `/usr/bin/python3`) → **125 passed, 1214 deselected in 64.56 s**.
- Gate absent from the tree (validator moved aside, restored afterwards):
  `tests/test_netlist_pad_map_active_commit.py` → **3 passed, 5 failed** — the three
  static controls run (hook wiring, CI wiring, fail-closed absence) and the five
  gate-dependent controls are RED with
  `RED: tracker/hardware/netlist_pad_map.py does not exist yet`. Deliberately not a
  skip: a skipped control reads as a pass in a summary line. In CI that state cannot
  occur: the workflow step `test -f "$GATE"` exits 1 before pytest is reached.

### The gate's verdict on the committed v2 netlist — first a real finding, now repaired

At the time this wiring was written the gate refused the committed netlist with three
real defects:

```
FAIL: U_MCU: net 'ETH_REFCLK' names pad '43', which DOES NOT EXIST in
      /usr/share/kicad/footprints/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod
FAIL: U_LR1: LoRa2021:LoRa2021_Castellated DOES NOT RESOLVE:
      /usr/share/kicad/footprints/LoRa2021.pretty/LoRa2021_Castellated.kicad_mod
FAIL: U_LR2: (same)
netlist-pad-map: FAIL: 25 components, 101 connected nodes, 3 defects
```

Those are gate/generator/netlist territory (not owned by this wiring change) and they
are why two pre-existing suites' "clean input should commit" cases surfaced. The owning
change has since repaired them — footprint, `fp-lib-table` and generator are modified in
the tree — and the gate on the same netlist now returns:

```
netlist-pad-map: PASS: 25 components, 106 connected nodes, 0 defects;
                 resolution/existence/module function only, NOT ERC/DRC/parity
```

The wiring is unchanged by that flip, and the tests were written to survive it: they
compare the commit's verdict with the gate's own verdict instead of asserting a
constant. Handling, deliberately:

- `tests/test_netlist_pad_map_active_commit.py::test_index_decides_not_the_worktree` is
  **verdict-agnostic**: it asserts the commit's verdict equals the gate's verdict while
  the worktree contradicts the index. It proves index/worktree separation, and it does
  NOT claim the netlist is clean.
- `tests/test_regulator_active_commit.py` keeps its regulator/diode claim (clean input
  passes the regulator gate, poisoned input is refused) and reports a pad-map refusal as
  `pad_map_refused(...)`: clean input passes `regulator-hook`, and a remaining refusal
  must be the pad-map gate by name. Nothing is silently absorbed — the failure text is
  in the assertion message.

