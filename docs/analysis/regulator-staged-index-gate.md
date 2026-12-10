# Regulator staged-index enforcement

Scope: source/netlist regression only. This gate does not inspect a PCB, run ERC
or DRC, or establish fabrication/order readiness. Board work and roadmap closure
remain pending; no board files are changed by this patch.

## Contract

TI SLVSAM2E section 6 assigns pad 4 to AGND and pad 5 to FB. The contract now
requires pad 4 on GND, pad 5 on REG_FB, and R_FB1 connecting REG_FB to GND with a
0R value. It retains the two-node REG_FB assertion against a feedback divider.
Both the committed netlist and isolated generator output must satisfy every
contract case. Generation never overwrites the committed artifact during tests.

## Enforcement decision

The active `.githooks/pre-commit` invokes
`scripts/git-hooks/pre-commit-regulator.py` before the legacy fab override.
Generator, netlist, contract, pin-map test, dispatcher, or active-control changes
trigger validation. The diode extension also triggers on `tests/test_base_station_v2_drev.py`.
`git checkout-index` extracts the five required inputs;
missing indexed files refuse even when good copies exist in the working tree.
The staged six pin-map cases, twenty contract cases and seven diode cases must pass without skips.
The interpreter follows `python3` on PATH (and its pytest installation); native
KiCad is unnecessary. Missing tooling or TMPDIR refuses validation.

This follows the existing RF hook's staged-snapshot pattern but extracts only
its five source inputs. Running only worktree tests was rejected because it
accepts staged-bad/worktree-good commits. Checking only the pad map was also
insufficient: feedback resistor value/connectivity defects must be checked on
the indexed netlist before any generation can hide them.

## Reproduction and measured controls

- Before correction, `python3 -m pytest tests/test_netlist_v2_contract.py -q`:
  **1 failed, 9 passed**; pad 4 was incorrectly asserted to be FB.
- Before hook implementation,
  `python3 -m pytest tests/test_regulator_active_commit.py -q`:
  **8 failed**; real defective commits were accepted.
- Cold review found a resistor-tie coverage gap. Added real-commit value/ground
  controls first; `python3 -m pytest tests/test_regulator_active_commit.py -q -k feedback`
  produced **2 failed, 8 deselected** before the isolated contract fixture fix.
- After fixes:
  `python3 -m pytest tests/test_regulator_active_commit.py tests/test_netlist_v2_contract.py tracker/hardware/base_station/test_regulator_pinmap_v2.py tracker/hardware/base_station/test_regulator_pinmap.py -q`
  produced **39 passed** (10 real-commit controls, 20 contract, 6 v2, 3 legacy).
- `/usr/bin/python3 -m pytest tests/test_rf_active_commit.py -q`: **5 passed**.
- `/usr/bin/python3 -m pytest tests/test_precommit_claim_gate.py -q`: **2 passed**.
- CI-shaped suite with distro KiCad Python:
  `/usr/bin/python3 -m pytest tests/ -q --tb=short --ignore=tests/test_pcb_pipeline_gates.py --ignore=tests/test_wing_order_export.py --ignore=tests/test_tht_solder_access.py`:
  **1161 passed, 33 skipped, 1 warning**, 481.68 seconds. The skips belong to
  unrelated suites, not regulator controls. The venv Python run initially had
  four native-KiCad environment failures plus two hook fixture failures; the
  latter were fixed by copying current dispatchers alongside the current hook.
  Test-generated SVG/netlist side effects were restored, not committed.

The active controls commit through the actual shipped hook with
`SKIP_FAB_GUARD=1`, proving that override cannot bypass this source check. They
cover accepted clean input, rejected original defective map, staged-bad with
working-copy repair for generator/netlist, feedback value and missing ground,
and each required staged input missing. Only disposable repository bootstrap
commits disable hooks; candidate commits do not.

CI explicitly runs the active controls in the blocking KiCad-free Tests job.
A fresh-context model review approved the corrected patch; the reviewer route
was `tier/worker-heavy`, not a verified cross-family or independent maintainer
review. Maintainer review and remote CI remain required before merging.
