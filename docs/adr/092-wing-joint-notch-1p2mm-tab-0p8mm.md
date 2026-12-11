# ADR-092 — The wing joint is a 1.2 mm milled notch with a 0.8 mm tab; ADR-046 §4's slot numbers are void

- **Status:** accepted (mechanical interface); supersedes **ADR-046 §4.1 slot width, tab
  thickness and solder-gap rows** and **§4.3 slot-tolerance rationale** only. ADR-046
  §4.2's Option A-vs-B decision, the land geometry, the net assignments and the keep-outs
  survive unchanged.
- **Date:** 2026-12-11
- **Supersedes:** ADR-046 §4.1 (rows `Wing tab thickness`, `Hub slot width`, `Nominal solder
  gap`) and §4.3 (slot tolerance rationale). Those rows cite a superseded document and
  describe a joint that cannot close.
- **Relates:** ADR-046 (wing interface), ADR-048 (v9 wing interfaces), ADR-049/053/065 (wing
  geometry), ADR-068 (hub outline), ADR-085 (seat rotations), ADR-125 (wing holes)
- **Evidence:** `docs/analysis/base-v2-pinmap-fix/wing-socket-mating-audit.md`,
  `docs/analysis/wing-fab-cost.md` §2.3/§7, `docs/analysis/FINDING-jw2-slot-clearance.md`
- **Reproduce:** `/usr/bin/python3 tracker/hardware/tmp_probes/socket_mating_check.py tracker/hardware/hub_board_v10.kicad_pcb`

---

## 1. The defect, measured

Three numbers were in play and no record named a winner between them:

| quantity | ADR-046 §4.1 said | what the boards actually are |
|---|---:|---:|
| hub cavity width | **0.9 mm ± 0.10** | **0.50 mm** (all four sockets) |
| wing tab thickness | **0.6 mm** | **0.80 mm** (`wing_board_v9.kicad_pcb`) |
| nominal solder gap | **+0.30 mm** | **−0.30 mm** (interference) |

Measured on `hub_board_v10.kicad_pcb`, inside each of `J_W1…J_W4`, the `Edge.Cuts` items are
a **U of three segments** — 0.500 mm at the mouth, 6.000 mm along the depth, 0.500 mm
closing — **open to the board edge**:

```
J_W1 (origin 0.000, 40.000):
  (0.000, 39.750) -> (6.000, 39.750)   len 6.000
  (0.000, 40.250) -> (0.000, 39.750)   len 0.500
  (6.000, 39.750) -> (6.000, 40.250)   len 0.500
  (6.000, 40.250) -> (0.000, 40.250)   len 6.000
```

So it is **a 0.5 × 6.0 mm notch cut into the edge**, not a slot that contains the lands. The
four lands sit at x = 3.000, size 4.0 × 1.2, at y = −2.7 / −0.9 / +0.9 / +2.7 — all outside
the notch's ±0.25 band, on **both** F.Cu and B.Cu.

That matches **neither** of ADR-046 §4.2's options: Option A is a 0.9 mm milled slot, Option B
is plain pads with no cut-out at all. **The 0.5 mm notch has no ADR, no spec line and no
stated purpose.** It is an undocumented fourth state.

## 2. Why the ADR-046 numbers could not have held anyway

ADR-046 §4.1 sources the 0.6 mm tab thickness to `docs/hardware-design.md` line 63. That file
is now a **29-line archive stub**; the real content moved to
`archive/docs/hardware-design.md`, where line 63 does say `Substrat: 0.6mm FR4`.

**But that line describes a 65 × 28 mm wing.** The same archive says so two lines earlier, and
ADR-046 §3 itself replaced the outline with **176 × 25 mm + tab**. So §4.1 kept a thickness
inherited from a superseded **smaller** wing while correctly updating the outline on the row
above it. The 0.6 mm figure is a **stale inheritance, not a measurement**: `wing_board_v9.kicad_pcb`
declares **0.80 mm** and its stackup agrees (0.035 + 0.51 core + 0.035 ≈ 0.8).

**Citation hygiene, stated plainly:** ADR-046 cites 17 distinct line numbers in
`docs/hardware-design.md`; **15 of them (46–48, 51–57, 62–64, 100, 162) are out of range** for
a 29-line file. They resolve only against the archive, and they describe the v1/v2 concept
document the stub itself says is "kept for history only — do not cite as authority". §4's
provenance therefore rests almost entirely on a superseded document. This ADR does not
re-establish those citations; it replaces the numbers that matter with board measurements.

## 3. The fab constraint that decides the width

From `docs/analysis/wing-fab-cost.md` §7 (JLCPCB capabilities **fetched live 2026-10-07**):

- **minimum NPTH slot 1.0 mm** (0.5 mm is the *plated* minimum, which is electrically wrong
  here — a plated slot is a copper barrel that would short the four `W<n>_*` lands)
- **NPTH slot tolerance ±0.2 mm**
- **board thickness tolerance ±0.1 mm** below 1.0 mm
- routed-slot copper clearance **≥ 0.2 mm**

The measured 0.50 mm notch is therefore **0.50 mm below the process minimum**, and the
0.9 mm figure ADR-046 proposed is **also below it**. Neither number could be manufactured as
a non-plated cut-out.

## 4. Decision

**The hub carries a 1.2 mm wide × 6.0 mm deep non-plated milled notch. The wing tab is
0.8 mm thick. Nominal gap 0.40 mm.**

Tolerance stack, using the live JLCPCB figures above (slot ±0.2, thickness ±0.1):

| slot | tab | nominal | **worst case** | best case | |
|---:|---:|---:|---:|---:|---|
| 0.5 | 0.6 | −0.10 | −0.40 | +0.20 | below fab min, interference |
| 0.9 | 0.6 | +0.30 | +0.00 | +0.60 | below fab min; can reach zero |
| 1.0 | 0.8 | +0.20 | **−0.10** | +0.50 | interference at worst case |
| **1.2** | **0.8** | **+0.40** | **+0.10** | **+0.70** | **positive in every corner** |
| 1.4 | 0.8 | +0.60 | +0.30 | +1.10 | also safe; wider than needed |

**1.2 mm is the narrowest width that stays positive through the whole tolerance stack.** 1.0
mm fails the worst case by 0.10 mm; 1.4 mm works but takes 0.2 mm more material out of a
25 mm-wide wing seat for no gain.

## 5. Reasoning: why this option and not the other two

**Not "narrow the tab to 0.5 mm."** It cannot be manufactured as a non-plated cut-out (fab min
1.0 mm), and it contradicts the substrate thickness the wing board actually uses. It would
also require a 0.5 mm wing panel — thinner, more flexible over 184 mm, and worth only
**6.51 g** across four wings (4.884 → 6.512 g each) while costing an unproven laminate.

**Not Option B (plain pads, no cut-out).** ADR-046 §4.2 already weighed this and chose the
slot for the first prototype: four 176 mm wings hand-aligned to 90° with no mechanical key is
the higher risk, and the joint's strength would be entirely the fillet. Nothing has changed
that argument. The measured notch is *already* closer to Option B than to Option A — but as an
**undocumented** state, so the fix is to make it a deliberate, specified cut-out rather than to
delete it.

**Why the wing is 0.8 mm and not 0.6 mm.** The 0.6 mm figure's only source is a superseded
65 × 28 mm wing; `wing_board_v9.kicad_pcb` is 0.80 mm with a consistent stackup. Adopting 0.6 mm
would change a wing panel that is not the subject of this ADR, for 6.51 g.

## 6. What this changes on the boards, and what it does not

**Changes (this ADR's scope):**

1. `Wing_Tab_4P.kicad_mod`: notch mouth **0.500 → 1.200 mm** (keep depth 6.000 mm, keep it
   open to the edge and centred on the seat).
2. `hub_board_v10.kicad_pcb` (and the generator `build_hub_board_v10.py`): inherit the new
   notch.
3. `D_BP2` must move clear of **J_W2**'s land row: measured **0.50 mm**, spec 1.5 mm.
4. `U_CUT4` must move clear of **J_W4**'s land row: measured **0.20 mm**, spec 1.5 mm — at
   0.20 mm the iron cannot reach the fillet at all.

**Does NOT change:**

- Land geometry (4.0 × 1.2 mm, 1.8 mm pitch, both faces), net assignments, `W<n>_RF`
  provision pad, the bypass-diode provision, silkscreen marking, seat rotations (ADR-085),
  the 6.0 mm insertion depth, the two-face tab joint of ADR-120 R1.
- **Hub laminate thickness.** This ADR does not choose 1.6 or 0.8 mm for the hub; see §8.

## 7. The plane the thickness debate actually lives in

The wing plane is **normal** to the hub plane. The wing's thickness (0.8 mm) is therefore
**horizontal** at the joint; the hub's laminate thickness is **vertical (Z)**.

So a hub 1.6 → 0.8 mm change:

- does **not** narrow the notch — that dimension is in-plane, and the notch is cut from the
  hub's edge;
- **does** halve the depth of material the notch passes through, and halves the vertical
  fillet bite on the front and back faces.

**The 0.40 mm gap is invariant to hub stackup.** An earlier note in this work claimed the two
were coupled; that was wrong, and the correction is recorded here so the coupling is not
re-asserted. The hub thickness question and the notch question are **independent**, and this
ADR settles only the notch.

## 8. Open items this ADR deliberately does not close

1. **Hub laminate thickness (1.6 vs 0.8 mm)** — still gated on the stiffness/stack-up check of
   ADR-055 D4 / ADR-062 D6, which is **not done**. The mass case is measured
   (`docs/analysis/base-v2-pinmap-fix/board-mass-audit.md`: 8.507 g), but the deflection case
   is not.
2. **Angular play at 1.2 mm.** Over a 6.0 mm insertion the nominal 0.40 mm gap permits
   **≈3.8°**, versus 2.86° at the old 0.9/0.6. `docs/fab/WING-JOINT-TRADE-STUDY.txt` already
   recorded that at 2.86° "the tab can still rattle — the ADR's wording 'keys the 90° angle'
   overstates it". **The notch bounds the angle; it does not fix it.** A fillet fixture is
   required either way, as ADR-046 §4.2 already states.
3. **Fillet volume at 0.40 mm.** ADR-046 §4.3 rejected ~1.0 mm slots because a 0.4 mm gap is
   "more solder than the joint needs". That judgement was written for a **0.6 mm** tab; with a
   0.8 mm tab the 0.40 mm gap **is** the joint's requirement, and the earlier preference is
   superseded rather than ignored.
4. **`archive/docs/hardware-design.md` as a source.** This ADR does not re-cite it. If any
   mechanical number is needed that only the archive holds, it must be re-measured on a board
   or re-decided here, not cited.
5. **Whether either board has been manufactured.** `docs/fab/FAB-REVIEW-STATE.md` records
   "NO ORDER HAS BEEN PLACED". If that is still true, this is a free change; if a wing panel
   exists at 0.8 mm with the old land positions, the tab geometry must be re-checked against
   the delivered part before the hub is cut.

## 9. For future sessions

**The one-line rule:** the wing joint is **1.2 mm notch, 0.8 mm tab, 0.40 mm nominal gap** —
and the notch width is set by the fab's NPTH minimum (1.0 mm) plus its ±0.2 mm tolerance, not
by a preference for a tighter fit.

- Files: `tracker/hardware/footprints/tracker_mechanical.pretty/Wing_Tab_4P.kicad_mod`,
  `tracker/hardware/build_hub_board_v10.py`, `tracker/hardware/wing_board/wing_board_v9.kicad_pcb`
- Check: `/usr/bin/python3 tracker/hardware/tmp_probes/socket_mating_check.py <board>` must
  exit 0 with **0 deviations** — slot width, slot depth, slot-reaches-edge, land size, land
  pitch, component keep-out and insertion corridor, on all four sockets.
- The two keep-out moves (`D_BP2`, `U_CUT4`) are part of the same change, not a follow-up.
- **Do not re-derive this from ADR-046 §4.1.** Those rows are void; read this record.
