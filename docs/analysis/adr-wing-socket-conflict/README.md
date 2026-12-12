# ADR-046 / ADR-048 adjusted: the wing-socket joint recorded as OPEN

**Measured 2026-12-11/12 against `tracker/hardware/hub_board_v10.kicad_pcb` (1.6 mm) and
`tracker/hardware/wing_board/wing_board_v9.kicad_pcb` (0.8 mm).**

Operator directive: *"Sounds good, let's go with your recommendation. Please adjust the ADRs
accordingly."* This records what was changed, on what evidence, and what was deliberately **not**
decided.

## What the board actually carries

`J_W1` (origin 0,40) has **four** `Edge.Cuts` segments forming a closed **6.000 × 0.500 mm
rectangle** — a 0.500 mm wide slit, 6.000 mm deep, cut in from the board edge at x=0 (board outline
is `gr_rect` 0,0 → 72,80). Its four lands sit at x=3.000, **4.0 × 1.2 mm**, at
y = −2.7 / −0.9 / +0.9 / +2.7, on both `F.Cu` and `B.Cu`.

The slit's long edges (y = ±0.250) come within **0.050 mm** of pads 2 and 3 — which are `GND` and
`/CUT_SENSE_W1`. Pads 1 and 4 are `/W1_SOLAR_P` and `/W1_SOLAR_N`.

The slit is therefore not free space beside a connector: it runs 0.05 mm from a ground land and a
cut-sense land. That is consistent with an isolation feature for the cut-sense channel, **but no
record in this repository states its purpose**, and none was invented.

## The joint arithmetic, recorded not resolved

- ADR-046 §4.1 as written: slot 0.9 − tab 0.6 = **+0.30 mm**
- Measured slit 0.50 − cited tab 0.6 = **−0.10 mm**
- Measured slit 0.50 − built wing 0.8 = **−0.30 mm**
- Measured slit 0.50 vs measured wing 0.8, correctly paired as a slot: **0.9 − 0.8 = +0.10 mm**,
  i.e. 0.05 mm per side, and the tolerance band (0.9 − 0.10 = 0.80 mm) equals the tab thickness
  exactly. A slot for a 0.8 mm tab with a fillet needs **≥ 1.0–1.1 mm**.

**The 0.6 mm tab was never sourced and is not the value in use.** ADR-046 cites `docs/hardware-design.md` line 63 for it;
that file is **29 lines long**, and the ADR cites that file at lines 8, 14, 46, 47, 51–57, 62, 63,
64, 100 and 162 — essentially the whole provenance of §4. The 0.6 mm figure is the least
trustworthy number in the ADR and it sized the entire joint.

## What was changed

1. **`docs/adr/046-wing-board-interface.md`** — appended **§9 CORRECTION**: the negative arithmetic,
   the corrected slit measurement, the land nets and the 0.05 mm gap, the stackup-orthogonality
   argument, an explicit retraction list, and the ordered list of what would close it.
2. **`docs/adr/048-v9-hub-wing-interfaces.md`** — appended **§8 CORRECTION**: the slot this ADR
   specifies is not on the board; 0.9 mm does not close against the measured tab.
3. **`docs/ssot/parameters.json`** — two entries registered **OPEN**, with anchors:
   `wing_tab_thickness` (0.6 cited / 0.8 measured, cited figure retracted) and `hub_slot_geometry`
   (0.9 specified / 0.5 built). Both carry `forbid` rules so an unannotated assertion of either
   contested value fails the gate.
4. **`tests/test_param_ssot.py`** — 18 controls total; **4 added here** (14 before, compared with
   `git show HEAD:tests/test_param_ssot.py | grep -c '^def test_'`).
5. **`docs/analysis/adr-wing-socket-conflict/`** — this file, `generate_notch_figure.py`,
   `notch-geometry.svg`, `notch-geometry.png`, `full-suite.log`.

**Neither ADR is moved to Accepted.** Both stay **Proposed**. The corrections record a measured
contradiction and the reasoning; the Option A-vs-B decision is the operator's, not mine.

## A defect found in an existing test, and fixed

`tests/test_claim_provenance.py` asserted `"0 registered" not in stdout` to catch a vacuous gate
pass. Adding a tenth registered parameter made the gate print `10 registered parameter(s) checked`,
which **contains the substring "0 registered"** — so a correct report failed the test. The check is
now a parsed count (`> 0`) with the same intent. This is the Rule-22 shape: a gate fired on correct
input, so the gate was wrong.

## Why the weight work still should not start

Not because of the negative gap — under Option B the gap is not the binding constraint. Because the
hub stackup (1.6 → 0.8 mm) is **vertical** and the slit is **horizontal**: thinning the hub thins the
depth the slit passes through and halves the vertical fillet bite, but it cannot narrow a 0.5 mm
horizontal slit. The 8.507 g laminate lever and this interface are **orthogonal**; measuring a thinner
stack now measures a board whose joint has no decision.

## Reproduce

```bash
cd <repo>                     # a worktree pinned to the tip, behind == 0
git fetch origin --quiet
git rev-list --left-right --count HEAD...origin/master
python3 scripts/param_ssot_check.py                                   # expect VERDICT: PASS
python3 docs/analysis/adr-wing-socket-conflict/generate_notch_figure.py \
        tracker/hardware/hub_board_v10.kicad_pcb                      # asserts before drawing
python3 -m pytest tests/test_param_ssot.py tests/test_claim_provenance.py \
                 tests/test_root_layout.py -q
```

The figure generator **asserts** the 0.500 × 6.000 mm slit, the 0.050 mm land gap and the board-edge
coincidence before emitting anything, so it fails rather than drawing a stale figure if the board
moves.

## Test evidence

- Full root suite: **1310 passed, 33 skipped, 31 subtests, 473.59 s, rc=0**
  (`full-suite.log` in this directory)
- `scripts/param_ssot_check.py`: **VERDICT: PASS (exit 0)**
- Targeted (`test_param_ssot`, `test_claim_provenance`, `test_root_layout`): **31 passed, 1 skipped**

## Proven RED before it was allowed to pass

- `test_wing_tab_forbid_rule_fires_on_an_unannotated_claim` and
  `test_slot_09_as_built_forbid_rule_fires_on_an_unannotated_claim` read the rule **as stored in
  the real registry** (not a hardcoded copy). Replacing the stored regex with `NEVER_MATCHES_XYZ`
  turned the control RED, proving it dies if the enforcement is removed.
- `generate_notch_figure.py` refused to draw on three successive wrong models of the geometry
  (0 Edge.Cuts segments, then 6.0 mm "width", then a dict comparison), which is how the
  three-segment/axis error in the first draft was caught.
