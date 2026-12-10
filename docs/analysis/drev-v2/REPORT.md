# Base-station v2 D_REV source polarity correction

## Scope and freshness

Private worktree `balloon-drev-20261210`, branch `fix/base-station-v2-drev`, created from freshly fetched `github/master` **c02eab395294e53e7fbbc7eb68ed51f32f67fbbf**. Subsequent `git fetch origin --quiet` succeeded; HEAD and origin/master both that hash; `git rev-list --left-right --count HEAD...origin/master` returned **0 0**. Root AGENTS read; parameter SSOT check exit 0. No edits to AGENTS, PCB routing, roadmap worktree or purchases.

This fixes one source-netlist defect; **NOT power-qualified or order-ready**. Integration rebased onto origin/master `6c0cd7a46bba87160f02d925bb3eece2e29b1bff`, including PR801 merge `52a0c091f99a27bab678aafe3bb74a953a3ff3df`. The corrected U_REG map from PR801 and corrected D_REV map are both preserved. Rebase freshness: HEAD `1a90d4704578b2c09f2ee6d3e28ad364445b9928`, ahead 2 / behind 0.

## Primary evidence and decision

Independently read installed KiCad libraries (9.0.9~ubuntu24.04.1), not just the preceding power audit:

- `/usr/share/kicad/footprints/Diode_SMD.pretty/D_SMA.kicad_mod`: pad 1 at (-2,0), pad 2 at (+2,0). F.Fab diode cathode bar at x=-0.64944 (lines 137–145); left cathode silk stripe x=-3.51 (57–65). Pad definitions 238–250.
- `/usr/share/kicad/symbols/Diode.kicad_sym`: SS34 extends SB120 (53881–53882), specifies D_SMA (53899). SB120_1_1 explicitly names pin 1 **K** and pin 2 **A** (10913–10949).
- KiCad's SS34 datasheet link, [Vishay SS32–SS36, document 88751](https://www.vishay.com/docs/88751/ss32.pdf), independently downloaded and text-extracted: page 1 states **“Polarity: color band denotes the cathode end.”** The source value is generic SS34, not a fully qualified procurement identity.

Source hashes are in `primary-evidence.txt`. The prior audit is `balloon-power-audit-20261210/docs/analysis/power-prestretch-audit-20261210/REPORT.md`, section “Additional base-station input blockers”.

**Decision:** J_PWR.1 supplies VIN_RAW; C_IN and regulator input branch are on VIN_PROT. For this series reverse-input protection topology, connect SS34 A/pad2 to RAW and K/pad1 to PROT. The old map was the opposite. Preserve the selected footprint and part, rather than relabel pad identities to conceal the error. A different selected part or topology requires a fresh pin-identity review. No speculative damage or powered-board claims.

Only two emitted pin/net assignments change (`scope-check.log`):

| D_REV pad | Function | Before | After |
|---|---|---|---|
| 1 | K | VIN_RAW | VIN_PROT |
| 2 | A | VIN_PROT | VIN_RAW |

## Executed regression

`tests/test_base_station_v2_drev.py` uses an independent pin oracle and checks BOTH committed netlist and generation in a temporary directory, without importing generator constants or overwriting the committed netlist. It requires SS34/D_SMA identity, exactly two assignments and no duplicate pad. Five single-fault mutations reject reversal, missing pad, wrong part, wrong footprint and duplicate pad.

- **True RED before production edit:** `python3 -m pytest tests/test_base_station_v2_drev.py -q` → exit 1, seven failures on old map (two artifact assertions plus five good-control prerequisites). `red.log`.
- Generator repaired and actually executed: `python3 tracker/hardware/base_station/gen_base_station_netlist_v2.py`.
- **GREEN:** `python3 -m pytest tests/test_base_station_v2_drev.py tests/test_netlist_v2_contract.py -q` → **17 passed**, exit 0. `green.log`.
- `make test-unit` → exit 0, final pytest section **94 passed**. `unit.log`.
- Broad suite using `.github/workflows/test.yml` native-suite exclusions plus `--continue-on-collection-errors`: **1110 passed, 57 skipped, 4 failed**. `full-suite.log`. The four failures were subprocesses unable to import pcbnew while their parent could. Re-run of all four files with `PYTHONPATH=/usr/lib/python3/dist-packages` → **14 passed**, exit 0; KiCad deprecation warning remains. No full-suite-green claim. Tests regenerated unrelated board SVGs and wing netlist; those test side effects were restored, not committed.

Normal blocking CI (`.github/workflows/test.yml`, `python -m pytest tests/`) discovers the new test without extra dependencies or skips. This gate establishes source diode identity/polarity only, not overall circuit readiness.

## Enforcement and remaining blockers

`git config --show-origin --get core.hooksPath` resolves to `.githooks`. After PR801 merged, its `scripts/git-hooks/pre-commit-regulator.py` now extracts the staged diode test alongside the generator, netlist, regulator test and contract. Diode-test changes/deletions trigger the gate; six regulator, twenty contract and seven diode tests must run without skips. The actual hook invokes it before `SKIP_FAB_GUARD`.

### Integration evidence

- **RED**, before hook extension: `python3 -m pytest tests/test_regulator_active_commit.py -q --tb=short` → **4 failed, 12 passed** (`hook-red.log`). Defective staged generator/netlist with repaired worktree, poisoned staged diode test and deleted staged diode test were wrongly accepted.
- **GREEN**: `python3 -m pytest tests/test_regulator_active_commit.py tests/test_base_station_v2_drev.py tests/test_netlist_v2_contract.py tracker/hardware/base_station/test_regulator_pinmap_v2.py tracker/hardware/base_station/test_regulator_pinmap.py tests/test_precommit_claim_gate.py -q --tb=short` → **54 passed**, zero skipped (`integration-green.log`). Includes 16 real normal-commit controls and clean staged acceptance with a differing worktree.
- Blocking KiCad-free CI explicitly executes 16 commit controls plus seven diode tests, asserting exactly **23 non-skipped** cases. Source-only limits are unchanged.
- Full CI-shaped source suite: `/usr/bin/python3 -m pytest tests/ -q --tb=short --ignore=tests/test_pcb_pipeline_gates.py --ignore=tests/test_wing_order_export.py --ignore=tests/test_tht_solder_access.py` → **1174 passed, 33 skipped, 1 KiCad deprecation warning**, exit 0 in 499.13 s (`integration-suite.log`). The skips are unrelated suites; all focused power controls ran. Test-generated board SVGs and wing netlist were restored, not committed.
- `make test-unit` → exit 0; final Python section **94 passed** (`integration-unit.log`).
- Isolated generator output equals the complete committed netlist **byte for byte**, SHA256 `0710bd6df7c8915ec89f169e593671541b1e296727eeae28e8407ec0bd58278b` (`integration-parity.log`). Reproduce by copying the generator to a temporary directory, executing it there, and comparing its output with the committed artifact. U_REG 1/4/9=GND, 2=VIN_PROT, 3=REG_EN, 5=REG_FB, 6=+5V_PCBA, 7=REG_SW, 8=REG_PG; D_REV 1=VIN_PROT, 2=VIN_RAW.
- Post-merge master `52a0c091f99a27bab678aafe3bb74a953a3ff3df`: [Host Unit Tests 48602342253](https://github.com/felixfelix-bot/balloon-fresh/actions/runs/48602342253) **completed/success** and [Tests 48602341964](https://github.com/felixfelix-bot/balloon-fresh/actions/runs/48602341964) **completed/success**, freshly checked through `gh run list --commit`.
- Fresh-context read-only review: **APPROVE**, no findings. Served route `tier/worker-heavy`; not a verified cross-family or independent maintainer review.

**Decision:** extend the existing staged-snapshot dispatcher rather than add a second hook. Real commits test its invocation before the fab skip. No PCB file, readiness threshold or waiver is changed.

The **9–18 V source versus 17 V regulator recommended-input maximum remains BLOCKED**. Diode forward drop is load-dependent, not a guaranteed maximum-voltage clamp; SMBJ18A does not establish a 17 V input ceiling. This PR adds no waiver. Coordinated input envelope/protection and downstream source/schematic/PCB parity, electrical/thermal/transient bench qualification and assembly readiness remain separate gates. No PCB was routed or changed.

## Visual

![Annotated source connectivity before and after](before-after.png)

Reproduce: `python3 docs/analysis/drev-v2/render.py` (Pillow). The renderer reads baseline git netlist and current emitted netlist and annotates their pad maps. It is an explanatory source-connectivity schematic diagram, **not a native KiCad schematic or PCB render**. Other branches omitted; no 3D model/physical continuity claim. Visually inspected for legibility and polarity direction.
