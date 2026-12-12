# ADR-092 — The wing joint is Option A: a 1.2 mm milled notch, 0.8 mm tab, 0.40 mm gap

## CORRECTION (2026-12-12): accepted direction, qualification still OPEN

**This additive amendment takes precedence over the historical claims below, including
its heading, status summary and §10 rule.** It clarifies the accepted decision; it does
not reverse Option A or authorise a hardware change. The operator (c08r4d0r) approved
**Option A as the design direction**. The **1.2 × 6.0 mm non-plated notch and 0.8 mm tab
are candidate dimensions**, not established fabricated dimensions or a qualified joint.
The 0.40 mm gap is candidate arithmetic (1.2 − 0.8), not a measured finished-part gap.

### Superseded premises and bounded evidence

The following claims in §§1–7 and §10 are retained below as **superseded historical
reasoning**, not qualification evidence. Source snapshot: `c35fe14e46bbee952bfec94de397f52ad8746b62`.

- **Wing thickness is internally inconsistent.** In
  `tracker/hardware/wing_board/wing_board_v9.kicad_pcb`, `general.thickness` says
  0.8 mm, but the explicit stack is **0.035 + 0.51 + 0.035 + 0.01 + 0.01 = 0.60 mm**
  including mask (0.58 mm without mask). The claims that the stack agrees with 0.8 mm,
  or that 0.8 mm is a measured finished panel thickness, are retracted. Neither field
  proves the finished tab thickness; reconcile the intended and supplier-approved stackup.
- **J_W1 has four Edge.Cuts segments forming a closed rectangular contour**, with one
  side coincident with the hub perimeter, not a U of three segments. The four endpoint
  pairs already printed in §1 demonstrate this. The contour alone establishes neither
  manufacturing interpretation nor historical purpose.
- **Nearest pad inner edges are at ±0.30 mm**, not ±0.65 mm: centres ±0.90 mm minus
  half-width 0.60 mm. Against the existing ±0.25 mm contour walls, the nominal separation
  is 0.05 mm. Widening to ±0.60 mm in place intersects those pads. A compatible mating
  pad layout must be designed and checked on both boards; §7's promise to preserve pitch
  while re-spacing is not an established solution.
- **Supplier limits depend on process and feature classification.** The historical
  capability figures and tolerance table are assumptions, not current CAM approval.
  They do not prove that 1.2 mm is uniquely necessary, that every narrower edge feature
  is impossible, or that a plated feature necessarily shorts all lands. Obtain approval
  for the actual contour, copper clearances, stackup and tolerance allocation.
- **Hub thickness is Z; the slot/tab gap is in-plane.** Changing hub laminate thickness
  does not change that in-plane gap. It can affect engagement and joint mechanics, which
  still need qualification. A checker message implying otherwise is not authority.

### Hold and relationship to the registry

**Qualification remains on hold** pending (1) a reconciled finished wing/tab stackup,
(2) compatible mating geometry and pad/net correspondence on both boards, (3) supplier
CAM approval and a defensible tolerance/clearance budget, and (4) joint qualification,
including insertion, soldering, angular control and mechanical loading. Passing a docs
check, a render, a consultant review or the current geometry checker cannot release this hold.
The older mass-audit and deflection claims are outside this bounded correction and are
explicitly **excluded as joint-qualification evidence**. No present order/manufacture state
is inferred from the stale `FAB-REVIEW-STATE.md` quotation in §9.

The companion reconciliation is [PR817](https://github.com/felixfelix-bot/balloon-fresh/pull/817),
covering ADR-046/048 and `docs/ssot/parameters.json`. Its wing-tab/slot **OPEN** state is to
mean **dimensional and hardware qualification outstanding**, not reversal of the accepted
Option A direction. Earlier wording that leaves A-vs-B undecided is superseded by this
clarification; the PR817 reconciliation must retain that distinction. Its published Astra
review at `16d3cb031ad0955fc2ed7e4ef771ae6171949ffb` does not itself qualify hardware.
See also the additive note in [the socket spec](../WING-TO-HUB-SOCKET-SPEC.md).

---

**Historical record follows; superseded claims are scoped by the correction above.**

- **Status:** accepted (mechanical interface, **Option A chosen**); supersedes **ADR-046 §4.1
  slot width / tab thickness / solder gap**, **§4.3 slot-tolerance rationale**, and resolves the
  **A-vs-B interface question that ADR-046 §4.2 left recommended-but-unbuilt**.
- **Date:** 2026-12-11
- **Revision 2 (2026-12-11):** re-framed from "here are the numbers" to **"Option A or Option
  B"** — the earlier draft compared two different joint concepts as though they were one
  arithmetic. Adds the Astra consult (§6), the 0.05 mm copper-clearance defect it found (§4),
  and the `TODO(unverified)` marking the reviewer asked for (§3). Numbers unchanged; the
  *decision* is now named and its alternative costed.
- **Supersedes:** ADR-046 §4.1 (three rows), §4.3 (whole subsection)
- **Relates:** ADR-046/048 (wing interface), ADR-049/053/065 (wing geometry), ADR-068 (hub
  outline), ADR-085 (seat rotations), ADR-120 R1 (two-face tab), ADR-125 (wing holes)
- **Evidence:**
  - `docs/analysis/base-v2-pinmap-fix/wing-socket-mating-audit.md` (measurement)
  - `docs/analysis/base-v2-pinmap-fix/notch-J_W1.png` (close-up rendered for the consultant)
  - `docs/analysis/wing-fab-cost.md` §2.3/§7 (JLCPCB capabilities, fetched live 2026-10-07)
  - `docs/analysis/FINDING-jw2-slot-clearance.md` (the 0.05 mm clearance, first seen 2026-11-07)
- **Consult:** Astra, served model **`gpt-6-astra`** — question and verdict quoted in §6
- **Reproduce:** `/usr/bin/python3 tracker/hardware/tmp_probes/socket_mating_check.py tracker/hardware/hub_board_v10.kicad_pcb`

---

## 0. The decision this record actually makes

ADR-046 §4.2 offered two joints, recommended **Option A**, and the board was built in
**neither** state:

| | ADR-046 §4.2 says | `hub_board_v10` measures |
|---|---|---|
| **Option A** | 0.9 mm milled slot × 6.0 mm deep, lands flanking | **not this** |
| **Option B** | plain pad pair, **no cut-out at all** | **not this** |
| what exists | — | **0.50 × 6.00 mm edge notch**, open to the edge, lands at x = 1.0…5.0 lying **outside** its ±0.25 band, on both faces |

A 0.5 mm notch is an **undocumented third state** — no ADR, no spec line, no stated purpose.
Because it belongs to no option, "is the slot wide enough?" has no answer: the question
presupposes a design that was never chosen. That is why the previous draft's arithmetic could
not produce a verdict — it compared two different joint concepts.

**Decision: Option A — a milled edge notch, 1.2 mm wide × 6.0 mm deep, non-plated, with the
wing tab at 0.8 mm.**

Reasons in order of weight:

1. **The insertion stop and angle bound are worth keeping.** Four 176 mm wings hand-soldered at
   90° with no mechanical key is the higher risk; that argument (ADR-046 §4.2) has not changed.
   Under Option B the joint's strength is entirely the fillet.
2. **The board already carries a cut-out**, so Option A is a *re-dimension*, not a new
   fabrication step. Option B means deleting Edge.Cuts geometry from a footprint shared by four
   interfaces and re-qualifying the joint.
3. **A notch with no ADR is a reason to specify the feature, not to delete it.**

**Cost of Option B, stated so the choice is not free:** the fillet carries peel, shock and the
176 mm lever arm, and the 90° angle must be fixtured by hand for four wings. If Option B is
ever revisited, this is what must be answered — not the slot width.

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
25 mm-wide wing seat for no gain. The 0.9 mm figure is not merely tight — at nominal it leaves
**0.05 mm per side**, and it is below the fab minimum, so it was never manufacturable.

### 4a. The checker's own unit defect, fixed

The first version of `socket_mating_check.py` computed the notch from each `Edge.Cuts`
segment's **bounding box**, which inflates every dimension by half the 0.05 mm stroke width.
It reported a clearance of **0.025 mm**; the real copper-to-centreline distance is
**0.050 mm**. The router follows the **centreline**, so the tool now uses segment endpoints.
Both numbers are below the 0.2 mm rule, so the verdict did not change — but the reported
figure was wrong and is now reproduced correctly. This is the second defect in the checker
found by re-deriving its output rather than trusting it (see §10 on the first).

## 5. The measured defect that blocks simply widening the notch

**Copper sits 0.05 mm from the notch wall: measured, and it is a fab violation.**
Pads 2 and 3 span y = 38.50–39.70 and 40.30–41.50; the notch walls are at y = 39.75 and 40.25.
Each clearance is **0.050 mm**, against JLCPCB's **≥0.2 mm** routed-slot copper clearance
(§3). `docs/analysis/FINDING-jw2-slot-clearance.md` first saw this on 2026-11-07 as a DRC
item and correctly identified it as pad-to-**slot**, not pad-to-edge.

**Consequence for the decision:** widening the mouth from 0.50 to 1.20 mm *in place* would put
a wall **through** pads 2 and 3. The notch cannot be re-dimensioned on its own — **the land row
must move**. For a 1.2 mm notch with ≥0.2 mm copper each side, the inner pad edges must sit
**≥0.8 mm** from the notch centreline; they are at **0.65 mm** today.

This was found by the consultant (§6), not by my own checker. It is recorded here because it
changes the work: items 1 and 2 of §7 cannot be done separately.

Other measured defects, **independent of the A-vs-B choice** and actionable now:

| defect | measured | requirement |
|---|---|---|
| `D_BP2` in J_W2's iron-access zone | 0.50 mm | 1.5 mm (SPEC §4) |
| `U_CUT4` in J_W4's iron-access zone | 0.20 mm | 1.5 mm (SPEC §4) |

At 0.20 mm the iron cannot reach the fillet at all, whatever the interface becomes.

## 6. Reasoning: why Option A, and why not the alternatives

**Not "narrow the tab to 0.5 mm."** It cannot be manufactured as a non-plated cut-out (fab min
1.0 mm), and it contradicts the substrate thickness the wing board actually uses. It would
also require a 0.5 mm wing panel — thinner, more flexible over 184 mm, and worth only
**6.51 g** across four wings (4.884 → 6.512 g each) while costing an unproven laminate.

**Not Option B (plain pads, no cut-out).** Costed in §0: the fillet then carries peel, shock and
the 176 mm lever arm with no insertion stop, and four wings must be fixtured by hand at 90°.
The measured notch is *already* closer to Option B than to Option A — but as an
**undocumented** state, so the fix is to make it a deliberate, specified cut-out rather than to
delete it.

**Why the wing is 0.8 mm and not 0.6 mm.** The 0.6 mm figure's only source is a superseded
65 × 28 mm wing; `wing_board_v9.kicad_pcb` is 0.80 mm with a consistent stackup. Adopting 0.6 mm
would change a wing panel that is not the subject of this ADR, for 6.51 g. **The 0.6 mm figure
is marked `TODO(unverified)`/superseded — its primary source is unreachable, per §2.**

## 6a. Consult: Astra, and what it did and did not settle

Sent `docs/analysis/base-v2-pinmap-fix/notch-J_W1.png` — rendered from the real geometry at a
1 mm labelled grid, F.Cu and B.Cu pads distinguished — asking whether the notch is a keying
feature, a stress relief, or an artefact.

**Served model: `gpt-6-astra`.** Verdict in its own words:

> "The geometry does not establish a 'most likely' purpose among (a), (b), and (c)… A possible
> **(d) is an intended locating/interlocking slot with an incorrect or obsolete width**, but that
> remains a hypothesis… **do not accept this as a correctly sized wing-tab slot**, and do not
> label it stress relief merely because it is narrow."

It produced the finding that changed this record: a 0.50 mm notch centred in a 0.60 mm
inter-pad gap leaves "nominally **0.05 mm** of board surface between each notch side and the
neighbouring copper edge" — which I confirmed against the pad bounding boxes (§5).

**What it settles:** the notch's *purpose* is not determinable from the drawing, so no record
may assert one. **What it does not settle:** A vs B. That is a design decision, made in §0 on
mechanical grounds, not a geometric inference.


## 7. What this changes on the boards (NOT applied)

**Changes, and the first two cannot be separated (§5):**

1. `Wing_Tab_4P.kicad_mod`: notch mouth **0.500 → 1.200 mm**, and the four lands **re-spaced**
   so each inner pad edge sits **≥0.8 mm** from the notch centreline (currently **0.65 mm**) —
   otherwise a 1.2 mm notch puts copper 0.05 mm from the wall, below the 0.2 mm fab rule.
2. `hub_board_v10.kicad_pcb` and `build_hub_board_v10.py` inherit (1);
   `socket_mating_check.py` must then exit 0.
3. `D_BP2` moved clear of **J_W2**: measured **0.50 mm**, spec 1.5 mm.
4. `U_CUT4` moved clear of **J_W4**: measured **0.20 mm**, spec 1.5 mm.

**Do these two first, independently of everything above:** at 0.20 mm the joint cannot be
hand-soldered whatever the interface becomes.

**Does NOT change:** land size (4.0 × 1.2 mm) and pitch (1.8 mm), the two-face land set, net
assignments, the `W<n>_RF` provision pad, the bypass-diode provision, silkscreen, seat rotations
(ADR-085), the 6.0 mm insertion depth, the ADR-120 R1 two-face tab joint, and **hub laminate
thickness** (§9).

## 8. The plane the thickness debate lives in — corrected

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

## 9. Open items this ADR deliberately does not close

1. **Land row / notch-wall spacing** (§5) — must be resolved *with* the widening. The two
   cannot be done separately: widening in place puts a wall through pads 2 and 3.
2. **Hub laminate thickness (1.6 vs 0.8 mm)** — still gated on the stiffness/stack-up check of
   ADR-055 D4 / ADR-062 D6, which is **not done**. The mass case is measured
   (`docs/analysis/base-v2-pinmap-fix/board-mass-audit.md`: 8.507 g), but the deflection case
   is not.
3. **Angular play at 1.2 mm.** Over a 6.0 mm insertion the nominal 0.40 mm gap permits
   **≈3.8°**, versus 2.86° at the old 0.9/0.6. `docs/fab/WING-JOINT-TRADE-STUDY.txt` already
   recorded that at 2.86° "the tab can still rattle — the ADR's wording 'keys the 90° angle'
   overstates it". **The notch bounds the angle; it does not fix it.** A fillet fixture is
   required either way, as ADR-046 §4.2 already states.
4. **Fillet volume at 0.40 mm.** ADR-046 §4.3 rejected ~1.0 mm slots because a 0.4 mm gap is
   "more solder than the joint needs". That judgement was written for a **0.6 mm** tab; with a
   0.8 mm tab the 0.40 mm gap **is** the joint's requirement, and the earlier preference is
   superseded rather than ignored.
5. **`archive/docs/hardware-design.md` as a source.** This ADR does not re-cite it. If any
   mechanical number is needed that only the archive holds, it must be re-measured on a board
   or re-decided here, not cited.
6. **Whether either board has been manufactured.** `docs/fab/FAB-REVIEW-STATE.md:7` records
   "NO ORDER HAS BEEN PLACED". If that is still true, this is a free change; if a wing panel
   exists at 0.8 mm with the old land positions, the tab geometry must be re-checked against
   the delivered part before the hub is cut.

## 10. For future sessions

**The one-line rule:** the wing joint is **Option A — 1.2 mm notch, 0.8 mm tab, 0.40 mm nominal
gap**, and the width comes from the fab's NPTH minimum (1.0 mm) plus its ±0.2 mm tolerance
applied to the **measured** 0.8 mm tab — not from a preference for a tighter fit.

- Files: `tracker/hardware/footprints/tracker_mechanical.pretty/Wing_Tab_4P.kicad_mod`,
  `tracker/hardware/build_hub_board_v10.py`, `tracker/hardware/wing_board/wing_board_v9.kicad_pcb`
- Check: `/usr/bin/python3 tracker/hardware/tmp_probes/socket_mating_check.py <board>` must
  exit 0 — slot width, depth, edge reach, land size, pitch, component keep-out and insertion
  corridor, on all four sockets. **It does not yet check copper-to-notch clearance**, so it
  cannot claim a full pass until that is added.
- The pad re-spacing (§5) and the notch width are **one change**; the two keep-out moves
  (`D_BP2`, `U_CUT4`) can be done independently and should be done first.
- **Do not re-derive this from ADR-046 §4.1.** Those rows are void and cite an archived
  document describing a different wing. Read this record.
- **Do not state a purpose for the notch.** Astra: the drawing does not establish one.
