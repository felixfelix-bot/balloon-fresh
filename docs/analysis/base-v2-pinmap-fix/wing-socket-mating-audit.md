# Wing-socket mating geometry: measured on the boards, against ADR-046

**Status:** measurement. **Decided 2026-12-11: ADR-092** — 1.2 mm notch, 0.8 mm tab, 0.40 mm gap. Nothing ordered; the board edits are not yet applied.
Measured 2026-12-11 on `hub_board_v10.kicad_pcb` and
`tracker/hardware/wing_board/wing_board_v9.kicad_pcb`, `pcbnew 9.0.9`.
Reproduce with `tracker/hardware/tmp_probes/socket_mating_check.py <board>`.

This is the interface the weight question runs into. Board thickness is not a free
parameter here, and the geometry below is why.

## What the records specify

`docs/adr/046-wing-board-interface.md` §4.1/§4.3 and `WING-TO-HUB-SOCKET-SPEC.md` §2:

| quantity | specified | source |
|---|---|---|
| Hub slot | **0.9 mm wide × 6.0 mm deep**, ±0.10 | ADR-046 §4.2, SPEC §2.1 |
| Wing tab thickness | **0.6 mm** (= wing substrate) | ADR-046 §4.1, `docs/hardware-design.md` l.63 |
| Nominal solder gap | **0.30 mm** (0.9 − 0.6) | ADR-046 §4.1, "derived" |
| Land | 4.0 × 1.2 mm, pitch 1.8 mm | SPEC §2 |
| Component keep-out | none within **1.5 mm** of the land row | SPEC §4 |

ADR-046 §4.1 turns that gap into a tolerance statement: 0.30 mm over a 6.0 mm insertion
permits **2.86°** of angle, and §4.3 rejects ~1.0 mm slots *because* a 0.4 mm gap is more
solder than the joint needs. **The whole joint rationale is arithmetic on 0.9 − 0.6.**

## What the boards measure

### Hub slot width: 0.50 mm, not 0.9 mm

`J_W1…J_W4` each carry a routed slot as `Edge.Cuts` graphics inside the footprint:

```
J_W1 slot: 0.50 mm wide x 6.05 mm deep, reaches the left edge (0.03 mm)
J_W2 slot: 0.50 mm wide x 6.05 mm deep, reaches the bottom edge
J_W3 slot: 0.50 mm wide x 6.05 mm deep, reaches the right edge
J_W4 slot: 0.50 mm wide x 6.05 mm deep, reaches the top edge
```

This is not news — `docs/analysis/FINDING-jw2-slot-clearance.md` measured the same
`0.50 × 6.00 mm` slot on 2026-11-07 and correctly re-diagnosed a DRC report as
pad-to-**slot** clearance rather than pad-to-board-edge.

**What that finding did not check, and this one does: the slot is narrower than the tab
thickness the same ADRs require.**

| | specified | measured | consequence |
|---|---:|---:|---|
| slot width | 0.90 ± 0.10 | **0.50** | **0.40 mm narrower** |
| wing tab thickness | 0.60 (cited, dangling) | **0.80** (wing board **as designed**) | **0.30 mm thicker** |
| gap the fillet fills | **+0.30** | **−0.10 (0.50−0.60) or −0.30 (0.50−0.80)** | **interference: the tab cannot enter** |

A 0.60 mm tab cannot pass a 0.50 mm slot, and the wing board as designed is **0.80 mm**,
which is worse. The 0.9 − 0.6 = 0.30 gap that ADR-046 §4.3's tolerance argument rests on
does not exist on these two boards; the arithmetic is **negative either way**.

Two of the three numbers are in conflict with each other, and no record names a winner.
Per `AGENTS.md` ("a contradiction that names no winner is a DEFECT, not an ambiguity"),
that is the finding.

### Wing tab lands: 1.05 mm OUTSIDE the outline

`wing_board_v9.kicad_pcb`, `J1` (`WingTab_v9_4pin`), 4 pads:

```
pad 1 bbox -7.00 9.20 .. -3.00 10.40   distance to nearest outline edge 1.05 mm
pad 2 bbox -7.00 11.00 .. -3.00 12.20  distance to nearest outline edge 1.05 mm
pad 3 bbox -7.00 12.80 .. -3.00 14.00  distance to nearest outline edge 1.05 mm
pad 4 bbox -7.00 14.60 .. -3.00 15.80  distance to nearest outline edge 1.05 mm
outline x -8.05 .. 176.05
```

The pads span x = −7.00…−3.00, but the outline starts at **x = −8.05**, so these pads are
**inside** the outline (hence 1.05 mm clear) and the tab protrudes as the outline's own
−8.05…0 region. That part is consistent.

But note what it means for the joint: the wing's solder lands are **4.0 mm long, ending
1.05 mm short of the tab's outer end**, and the hub's lands are at x = +1.0…+5.0 from its
edge. With a 6.0 mm insertion the two land rows must overlap; with the measured 0.50 mm
slot they cannot, because the tab does not enter at all.

### The copper-to-notch clearance — found by the consultant, not by my checker

Astra, shown the rendered close-up, noted that a 0.50 mm notch centred in a 0.60 mm inter-pad
gap leaves "nominally 0.05 mm of board surface between each notch side and the neighbouring
copper edge". Confirmed against the pad bounding boxes:

```
pad 2: y 38.50..39.70      pad 3: y 40.30..41.50      notch walls y = 39.75, 40.25
wall 39.75 -> nearest pad-2 edge 0.050 mm
wall 40.25 -> nearest pad-3 edge 0.050 mm
```

**0.050 mm against JLCPCB's >= 0.2 mm routed-slot copper clearance** (wing-fab-cost.md §7).
A fab-rule violation on all four sockets, and the defect that makes the widening non-trivial:
a 1.2 mm notch applied in place would put a wall **through** pads 2 and 3. The land row must
move with the notch.

`FINDING-jw2-slot-clearance.md` saw this value on 2026-11-07 as a DRC item and correctly called
it pad-to-**slot** rather than pad-to-edge. It did not connect it to the notch-width question.

`tracker/hardware/tmp_probes/socket_mating_check.py` now checks it — the first version did not,
which is why the consultant found it and I did not.

### Component keep-out: two real violations

SPEC §4 requires no component body or courtyard within **1.5 mm** of the socket land row,
"because four 176 mm wings are soldered by hand at a 90° angle and the iron needs access to
both faces":

```
FAIL: J_W2 component D_BP2 at 0.50 mm (spec >= 1.5)
FAIL: J_W4 component U_CUT4 at 0.20 mm (spec >= 1.5)
```

`U_CUT4` at **0.20 mm** from the J_W4 land row is the worse of the two: an iron cannot
reach that joint. J_W1 (D1 at 1.50) and J_W3 (D_BP3 at 1.90) pass.

### Insertion corridor: clear

The 6.0 mm depth + 1.0 mm keep-out band inward from each interface edge is **CLEAR** on all
four sockets. So the slot region itself is unobstructed — the obstruction is at the fillet,
not in the corridor.

## Why this blocks the weight work specifically

The weight plan's biggest single lever is **1.6 mm → 0.8 mm laminate** (8.507 g). That
change:

1. does not touch the slot width, so it does not fix the 0.50 vs 0.90 conflict;
2. **does** change the hub's own edge thickness at the joint, which is the other half of
   the gap arithmetic — and the gap is already negative;
3. leaves the 1.05 mm land offset and the two keep-out violations untouched.

**Therefore: no thickness change can be evaluated until the slot/tab/gap triple is
resolved.** Measuring a thinner stack against a joint that cannot close measures the wrong
board. This is exactly the constraint stated in `board-mass-audit.md` §7, now with numbers
instead of a citation.

## What is unresolved, and who must decide

Three numbers disagree and I am not choosing between them silently, because all three
options change hardware:

1. **Widen the slot to 0.9 mm** (matches ADR-046 and the 0.6 mm tab). But the wing board is
   **0.8 mm**, so 0.9 mm gives a 0.1 mm gap, not 0.30. Would need the wing at 0.6 mm — which
   ADR-046 §4.3 and `docs/hardware-design.md` assume but this board does not do.
2. **Narrow the tab to 0.5 mm** — i.e. a 0.5 mm wing substrate. That contradicts the 0.6 mm
   substrate in `docs/hardware-design.md` l.63 and ADR-046 §4.3's whole tolerance argument.
3. **Change the joint to Option B (no slot, plain pads)** — ADR-046 already specifies it as
   the fallback and lists its cost: the fillet carries everything, no insertion stop.

A separate question, independent of the above: **is the wing board supposed to be 0.8 mm?**
ADR-046 §4.1 records the 0.6 mm tab thickness with its source as "`docs/hardware-design.md`
line 63" — but **that file is 29 lines long** (measured), so the citation is **dangling** and
the 0.6 mm figure has no reachable primary source. `wing_board_v9.kicad_pcb` declares
**0.80 mm**. Those two cannot both be the tab thickness, and the slot width depends on which
one is true.

This is a second unnamed contradiction, and it is a citation defect independent of the slot
question: per `AGENTS.md`, a record asserting a value it cannot cite is stale by definition.

`docs/analysis/wing-insolation-geometry.md` and the peel-coupon reviews repeat the
0.9 mm / 0.6 mm pair, so the 0.6 mm figure is widely assumed — assumed, not sourced.

## What this does not establish

Whether JLCPCB will route a 0.50 mm slot (their published minimum for a *plated* slot on
2-layer is 0.50 mm, per `docs/analysis/wing-fab-cost.md` §320 — so it may be at the limit,
and this is NPTH). It does not establish which of the three resolutions is correct, whether
either board has been manufactured, or that the keep-out violations matter for a specific
soldering fixture. Those need a decision and, for the fab question, a live capability check.

## Reproduce

```sh
/usr/bin/python3 tracker/hardware/tmp_probes/socket_mating_check.py \
  tracker/hardware/hub_board_v10.kicad_pcb        # exit 1: 6 deviations
/usr/bin/python3 tracker/hardware/tmp_probes/socket_mating_check.py \
  tracker/hardware/wing_board/wing_board_v9.kicad_pcb   # no J_W*: reports NO SOCKETS
```

The measured slot/tab gap arithmetic, all three cases:

```
slot 0.9 - tab 0.6 = +0.30 mm   (ADR-046 as written)
slot 0.5 - tab 0.6 = -0.10 mm   (measured slot, cited tab)
slot 0.5 - tab 0.8 = -0.30 mm   (measured slot, board as designed)
```

### Defects found in the checker itself, both preserved

**v1 — lands-reach-edge (false positive).** The first version required the four **lands** to
touch the interface edge and reported "1.05 mm short" on all four sockets. Wrong: the **notch**
is the interface at the edge and the lands flank it, so a land touching the edge would have no
notch beside it. Kept behind `--v1` rather than deleted, because it is the same defect class as
a gate that cannot reach its own inputs — it reported a measurement it never made.

**v2 — bounding-box dilation (wrong number).** The replacement computed the notch from each
`Edge.Cuts` segment's **bounding box**, inflating every dimension by half the 0.05 mm stroke
width: it printed **0.025 mm** copper clearance where the router's centreline is **0.050 mm**
from copper. Both are below the 0.2 mm rule so the verdict held, but the printed figure was
wrong. Now uses segment endpoints; re-derived value **0.050 mm** matches the pad bounding boxes.

### Defect found in the checker itself during this work

The first version required the **lands** to touch the interface edge and reported
"1.05 mm short" on all four sockets. That was a **false positive**: the slot is the
interface at the edge, the lands flank it, and a land at the edge would have no slot to sit
beside. The check was rewritten to measure the real `Edge.Cuts` slot geometry. It also
compared each pad with its own front/back mirror twin and reported 0.00 mm pitch, because
the footprint carries 8 pads for 4 numbers; it now collapses to one centre per number.

## The thickness lever and the socket are the SAME number (measured 2026-12-16)

The weight plan's largest single lever is **1.6 mm → 0.8 mm** on the hub (8.507 g of
laminate at 57.48 cm²). The question this file left open was whether a thinner hub can
still close the joint. Measured from the board files, not inferred:

| quantity | value | source |
|---|---:|---|
| hub board thickness | **1.600 mm** | `pcbnew` `GetBoardThickness()` on `hub_board_v10.kicad_pcb` |
| wing board thickness | **0.800 mm** | same call on `wing_board/wing_board_v9.kicad_pcb` |
| socket pads per `J_W<n>` | **8** for **4** numbers | pads 1–4 each exist twice |
| socket pad layer split | one per number on `F.Cu`, one on `B.Cu` | `GetLayerSet().Contains(F_Cu/B_Cu)` |
| socket pad XY | **identical** for each face pair | e.g. pad 1 at `y = 37.300` on both faces |
| drilled slot in the hub footprint | **none** (`drill 0.000 × 0.000`, `attr` SMD) | all 32 socket pads |
| pad size | 4.000 × 1.200 mm | all 32 |

**So the hub's socket is not a slot at all — it is a pair of copper lands on opposite
faces, separated by the board's own thickness.** The inserted wing tab slides between two
surface lands, and the electrical gap between them is the laminate.

That makes two levers the same lever:

- **Hub 1.6 mm → 0.8 mm** would put the two land faces **0.000 mm** apart against a
  **0.800 mm** wing tab. The tab cannot enter: it is exactly as thick as the gap, before
  any tolerance. With JLCPCB's **±0.1 mm** under-1.0 mm thickness tolerance the gap can go
  **negative by 0.2 mm**.
- The 8.507 g laminate saving is therefore **conditional on changing the joint**, not on
  merely editing a fabrication dropdown — exactly the constraint stated in
  `board-mass-audit.md` §7, now derived from pad geometry rather than cited.

**This supersedes the 1.2 mm notch discussion as the binding constraint.** ADR-092 chose a
1.2 mm NPTH notch / 0.8 mm tab, which presumes a *slot* cut through the board. This v10
footprint has no slot: it has surface lands. Both statements cannot describe the same
joint, so one of them is about a joint the board does not have.

### What this means for the weight plan, in order

1. **The 0.8 mm hub is not a thickness change; it is a joint redesign.** Any plan that
   quotes −8.507 g without reworking the socket is quoting a board that cannot accept its
   wings.
2. **A slot-based joint is the prerequisite**, because a slot's clearance is set by the
   cut width (independent of laminate thickness), while a face-land joint's clearance *is*
   the laminate. Only the slot form lets thickness and mating be chosen separately.
3. **The 1.0 mm NPTH floor is then binding on that slot**, per `docs/analysis/wing-fab-cost.md`
   — which is why ADR-092 chose 1.2 mm and why the earlier 0.9 mm and 0.5 mm variants were
   rejected.

### Reproduce

```bash
/usr/bin/python3 -c "
import pcbnew
for p in ('tracker/hardware/hub_board_v10.kicad_pcb',
          'tracker/hardware/wing_board/wing_board_v9.kicad_pcb'):
    b = pcbnew.LoadBoard(p)
    print(p, b.GetDesignSettings().GetBoardThickness()/1e6, 'mm')
fp = [f for f in pcbnew.LoadBoard('tracker/hardware/hub_board_v10.kicad_pcb').GetFootprints()
      if f.GetReference() == 'J_W1'][0]
for pad in fp.Pads():
    ls = pad.GetLayerSet()
    print(pad.GetNumber(), ls.Contains(pcbnew.F_Cu), ls.Contains(pcbnew.B_Cu),
          pad.GetPosition().y/1e6)
"
```

`pcbnew` lives in the distro python (`/usr/bin/python3`), not the project venv.

### Not claimed

No board, wing, footprint or ADR was changed by this measurement. The 0.8 mm candidate
remains **unqualified**, and the joint form (slot vs face-land) is still an open decision
that changes hardware. Nothing here authorises cutting, drilling or reordering.
