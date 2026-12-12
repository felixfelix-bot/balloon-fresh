# ADR-046 / ADR-048: design selected, joint qualification OPEN

**Measured 2026-12-11/12 against `tracker/hardware/hub_board_v10.kicad_pcb` (1.6 mm) and
`tracker/hardware/wing_board/wing_board_v9.kicad_pcb` (0.8 mm).**

Operator directive: *"Sounds good, let's go with your recommendation. Please adjust the ADRs
accordingly."* This records what was changed, on what evidence, and what was deliberately **not**
decided.

**Design authority / dependency:** PR815 ADR-092 at exact head
`c35fe14e46bbee952bfec94de397f52ad8746b62` (`origin/pr/board-mass-audit`,
`docs/adr/092-wing-joint-notch-1p2mm-tab-0p8mm.md`) selects **DESIGN Option A:
1.2 mm × 6.0 mm NPTH notch / 0.8 mm tab**. It supersedes ADR-046 §4.1's
slot/tab/gap values and §4.3 rationale and resolves §4.2's A-vs-B choice;
ADR-048's inherited 0.9 mm intent is superseded on the same basis.
This is an explicit cross-PR dependency, not a claim that ADR-092 has locally
landed; authority does not depend on merge order. The existing board does
**not implement this design and is not qualified**. Qualification remains **OPEN**.


## What the board actually carries

`J_W1` (origin 0,40) has **four** `Edge.Cuts` segments forming a closed **6.000 × 0.500 mm
rectangle** — a 0.500 mm wide slit, 6.000 mm deep, meeting the board edge at x=0 (board outline
is `gr_rect` 0,0 → 72,80). Its four lands sit at x=3.000, **4.0 × 1.2 mm**, at
y = −2.7 / −0.9 / +0.9 / +2.7, on both `F.Cu` and `B.Cu`.

The slit's long edges (y = ±0.250) come within **0.050 mm** of pads 2 and 3 — which are `GND` and
`/CUT_SENSE_W1`. Pads 1 and 4 are `/W1_SOLAR_P` and `/W1_SOLAR_N`.

The **0.05 mm is copper-to-cut clearance**, not the electrical pad gap: pads 2 and 3 have
**0.60 mm nominal copper separation**. Isolation, anti-bridging and cut-access functions are
unproven. Flanking pads alone do not rule out a tab-and-fillet joint. The coincident closed
contours are not a proven manufacturable open notch; CAM clarification is required.

## The joint arithmetic, recorded not resolved

- ADR-046 §4.1 as written: slot 0.9 − tab 0.6 = **+0.30 mm**
- Measured slit 0.50 − cited tab 0.6 = **−0.10 mm**
- Measured slit 0.50 − built wing 0.8 = **−0.30 mm**
- Proposed slot 0.9 vs CAD panel 0.8: **0.9 − 0.8 = +0.10 mm**, or 0.05 mm per side nominal.
  The proposed slot lower limit (0.9 − 0.10 = 0.80 mm) equals nominal panel thickness. This
  does not prove a nominal 0.9 mm slot impossible; tab/routing tolerances and assembly clearance
  are unresolved. A ≥1.0–1.1 mm minimum cannot be derived from fillet size alone.

Panel thickness in CAD is not a qualified mating-tab thickness. The negative slit clearances
apply only if the tab must pass through that opening.

**The 0.6 mm tab was never sourced and is not the value in use.** ADR-046 cites `docs/hardware-design.md` line 63 for it;
that file is **29 lines long**, and the ADR cites that file at lines 8, 14, 46, 47, 51–57, 62, 63,
64, 100 and 162 — essentially the whole provenance of §4. The 0.6 mm figure is the least
trustworthy number in the ADR and it sized the entire joint.

## What was changed

1. **`docs/adr/046-wing-board-interface.md`** — appended **§9 CORRECTION**: the nominal clearance arithmetic,
   the corrected slit measurement, the land nets and the 0.05 mm copper-to-cut clearance, the stackup-orthogonality
   argument, an explicit retraction list, and the ordered list of what would close it.
2. **`docs/adr/048-v9-hub-wing-interfaces.md`** — appended **§8 CORRECTION**: the slot this ADR
   specifies is not on the board; fit to the nominal panel remains unqualified.
3. **`docs/ssot/parameters.json`** — two entries registered **DESIGN SELECTED / QUALIFICATION OPEN**, with anchors:
   `wing_tab_thickness` (0.6 cited / 0.8 measured, cited figure retracted) and `hub_slot_geometry`
   (0.9 specified / 0.5 CAD contour). Both carry `forbid` rules so an unannotated assertion of either
   contested value fails the gate.
4. **`tests/test_param_ssot.py`** — 18 controls total; the wing-socket regression now requires
   the pinned PR815 design selection separately from OPEN qualification and local landing status.
5. **`docs/analysis/adr-wing-socket-conflict/`** — this file, `generate_notch_figure.py`,
   `notch-geometry.svg`, `notch-geometry.png`, `full-suite.log`.

**Neither ADR is moved to Accepted.** Both stay **Proposed**. The corrections record a measured
contradiction and the reasoning. **DECISION: withhold fabrication and interface changes pending
qualified mating geometry.** PR815 ADR-092 selects Option A at the exact head cited above;
the existing board neither implements nor qualifies that design. Do not retain, widen or delete
the slit based on an assumed function.

## A defect found in an existing test, and fixed

`tests/test_claim_provenance.py` asserted `"0 registered" not in stdout` to catch a vacuous gate
pass. Adding a tenth registered parameter made the gate print `10 registered parameter(s) checked`,
which **contains the substring "0 registered"** — so a correct report failed the test. The check is
now a parsed count (`> 0`) with the same intent. This is the Rule-22 shape: a gate fired on correct
input, so the gate was wrong.

## Why the weight work still should not start

Not because of the negative gap — under Option B the gap is not the binding constraint. Because the
hub stackup (1.6 → 0.8 mm) is **vertical** and the slit is **horizontal**: thinning the hub thins the
depth the slit passes through and changes the available joint height, but it cannot narrow a 0.5 mm
horizontal slit. The 8.507 g laminate lever and this interface are **orthogonal**; measuring a thinner
stack now measures a board whose joint is not qualified.

## Supplier guidance and consult limits

The [JLCPCB board-outline guide](https://jlcpcb.com/blog/pcb-board-outline)
(rechecked via indexed source excerpts 2026-12-12) lists CNC copper-to-edge clearance
**≥0.2 mm minimum / ≥0.3 mm recommended**, and mechanical-layer non-plated slot width
**≥0.8 mm minimum / ≥1.0 mm recommended**. These are published process guidance, not CAM
approval for this edge slit or its coincident contours. The 0.05 mm clearance and 0.5 mm
CAD slit are below those minima. Narrow drilled/plated slots are different processes.

`astra-response.md` records a text consult (served `gpt-6-astra`), not spatial or fabrication
approval. Its recalled 1.0 mm NPTH minimum is superseded by the verified guide above.
Qualification still needs the actual mating tab, tolerances, radiused corners, solder process
and explicit supplier approval of the perimeter. No fillet-derived minimum is established.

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

The figure generator **asserts** the 0.500 × 6.000 mm slit, the 0.050 mm copper-to-cut clearance and the board-edge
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
