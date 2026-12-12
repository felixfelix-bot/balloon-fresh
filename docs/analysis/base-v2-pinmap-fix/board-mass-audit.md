# Board mass reduction — measured audit, v10 carrier

Method: `tracker/hardware/tmp_probes/board_mass_audit.py <board>`, read-only, `pcbnew 9.0.9`
under `/usr/bin/python3`. Every number below is produced by that command; reproduce with

```sh
/usr/bin/python3 tracker/hardware/tmp_probes/board_mass_audit.py tracker/hardware/hub_board_v10.kicad_pcb
```

Constants stated rather than assumed: FR4 `1.85 g/cm³`, copper `8.96 g/cm³`, copper weight
`35 µm` on every layer. **Inner-layer copper may be 17.5 µm** — the board file does not
declare it, so every copper figure here is an upper bound. Copper areas come from measured
`GetFilledArea()` of real zones plus real track length × width, not from "two solid layers".

## 1. The 27.05 g figure, decomposed

| quantity | value | source |
|---|---:|---|
| outline area (closed polygon) | **57.48 cm²** | bbox 72.100 × 80.100 mm |
| declared thickness | **1.600 mm** | `GetDesignSettings().GetBoardThickness()` |
| copper layers | **4** | `GetCopperLayerCount()` |
| laminate at 1.60 mm | **17.014 g** | 57.48 cm² × 0.16 cm × 1.85 |
| copper, measured | **4.757 g** | 0.101 g tracks + 4.656 g zones |
| **bare board** | **21.771 g** | laminate + copper |
| **not PCB** | **5.279 g** | remainder of the 27.05 g: ESP32, headers, fitted parts, solder |

So the PCB is **21.77 of 27.05 g = 80.5 %**. The earlier assumption that components dominate
is wrong for this board; the laminate alone is 17.0 g. Conversely, a 74 % cut in laminate is
*not* a 74 % cut in the assembly — it is 12.6 g off 27.05 g, i.e. 46 %.

**Laminate vs thickness** (same 57.48 cm²):

- 1.60 mm → 17.014 g (baseline)
- 1.20 mm → 12.761 g (−4.254 g, −25 %)
- 1.00 mm → 10.634 g (−6.380 g, −37.5 %)
- 0.80 mm → 8.507 g (−8.507 g, −50 %)
- 0.60 mm → 6.380 g (−10.634 g, −62.5 %)

**Laminate vs area** (same 0.80 mm): every cm² removed is 0.148 g. Removing 10 cm² at
0.8 mm saves 1.48 g — comparable to dropping 0.4 mm of thickness over the full area (3.7 g).

## 2. Are the middle layers used? Yes — and one of them is a ground plane

Measured per layer on `hub_board_v10.kicad_pcb`:

| layer | tracks | track length | distinct nets | zone fill | fill % of outline |
|---|---:|---:|---:|---:|---:|
| F.Cu | 323 | 426.6 mm | 31 | 4784.5 mm² (GND) | 83.2 % |
| In1.Cu | 19 | 174.2 mm | 7 | **5273.9 mm² (GND)** | **91.8 %** |
| In2.Cu | 27 | 208.6 mm | 8 | 0 mm² | 0.0 % |
| B.Cu | 361 | 482.2 mm | 23 | 4788.0 mm² (+3V3, /VSCAP, GND) | 83.3 % |

- The trace counts match what was reported (323/361/19/27) and are reproduced exactly.
- **In1.Cu is the most heavily filled layer in the board** — a 91.8 % GND plane. It carries
  only 174 mm of signal, but it is the return path and the reason the 2.4 GHz modules have a
  reference plane. "In1 has only 19 segments" is true and misleading; deleting it is a
  power-integrity and radio change, not a fabrication dropdown.
- **In2.Cu has zero copper pour and 27 segments / 208.6 mm.** It is the only layer that could
  plausibly be dropped without touching a plane — and it is also the layer whose removal
  would force those 8 nets onto F/B. Not free, but far cheaper than losing In1.

## 3. What four → two layers is actually worth

Upper bound, from the measured filled areas (`35 µm`, `8.96 g/cm³`):

| copper on v10 | mass |
|---|---:|
| F.Cu pour 4784.5 mm² | 1.500 g |
| In1.Cu pour 5273.9 mm² (**the GND plane**) | **1.654 g** |
| In2.Cu pour 0 mm² | 0.000 g |
| B.Cu pour 4788.0 mm² | 1.502 g |
| **all pours** | **4.656 g** |
| tracks (sum length × width) | 0.101 g |
| **total** | **4.757 g** |

A two-layer board keeps the F and B pours: **3.002 g** of pour, plus tracks ≈ **3.07 g**.

- **Upper-bound saving from removing In1+In2 copper: 1.654 g** (all of it In1, the plane).
  With inner copper at 17.5 µm it would be ~0.83 g.
- Against that: at **unchanged finished 1.6 mm**, the laminate stays 17.0 g — the stack-up
  just gets thicker cores/prepreg. **Four→two layers at 1.6 mm is worth ≤1.65 g on a 21.77 g
  board, and that entire saving is the ground plane.**

**Thickness is the real lever: 1.6 → 0.8 mm saves 8.507 g, 5.1× the copper saving.**
And the two are not independent: dropping In1 costs the GND plane that the 2.4 GHz modules
currently sit on.

## 4. The board that already exists and was not in the comparison

`tracker/hardware/hub_board_f33.kicad_pcb` is **already 2-layer, 0.80 mm, 41.25 cm², 14
footprints, bare board 6.199 g** (laminate 6.105 g + copper 0.094 g).

That is **15.57 g lighter than v10's bare board** (−71.5 %) and it already has the thin
laminate the analysis recommends. It is 14 footprints, so it is a *partial* board, not a
finished flight design — but it demonstrates that the target stack is not hypothetical here,
and it is the right starting point to compare against rather than an abstract 50 × 60 mm.

`hub_board_v9.kicad_pcb` is 4-layer **0.60 mm**, 48.80 cm², 59 footprints, bare board
**9.309 g** — 12.46 g lighter than v10 with the full part set, because 0.6 mm over a slightly
smaller area beats everything else measured.

## 5. Where the area actually goes — measured courtyards on v10

Footprint courtyards, `B.Cu` 1176.3 mm² (20.5 %), `F.Cu` 2054.7 mm² (35.7 %). Largest:

| ref | courtyard | side | what it is |
|---|---:|---|---|
| U2 | **854.7 mm²** | F | 2.4 GHz radio module (largest single reservation) |
| U1 | 392.5 mm² | F | ESP32-S3-WROOM-1U |
| U_E28 | **379.7 mm²** | B | E28 module site |
| U3 | 317.6 mm² | B | LoRa2021 site |
| **U_C** | **317.6 mm²** | B | **third radio site — redundant for a two-radio build** |
| U5 | 124.9 mm² | F | GNSS |
| C_CAP1 + C_CAP2 | 86.4 each = **172.8 mm²** | F | supercapacitor sites |
| J_W1–J_W4 | 67.0 each = **268.0 mm²** | F | wing sockets (structural) |
| J_PROG | 57.3 mm² | F | programming header |
| J_HUB_PV | 48.3 mm² | F | panel connector |

**U_C alone is 317.6 mm² = 5.53 % of the board.** Removing that site and its routing
reservation is the single largest non-structural area win, and it is exactly candidate A.

### Keep / optional / remove, measured

![keep/optional/remove](keep-optional-remove.png)

`tracker/hardware/tmp_probes/annotate_keep_optional_remove.py` draws every courtyard box on
the real board and totals each class. Reproduce:

```sh
/usr/bin/python3 tracker/hardware/tmp_probes/annotate_keep_optional_remove.py \
  docs/analysis/base-v2-pinmap-fix/keep-optional-remove.png
```

| class | parts | courtyard | % of 5748 mm² | contents |
|---|---:|---:|---:|---|
| KEEP | 20 | **2084.2 mm²** | 36.3 % | U1 MCU, U2/U3 radios, U5 GNSS, U6, U7, U_HUB_CVT, J_HUB_PV, J_W1–W4, 8 tether/string holes |
| OPTIONAL | 7 | **341.9 mm²** | 5.9 % | C_CAP1/2 (112.1 each), J_PROG (59.3), U_CUT1–4 (14.6 each) |
| REMOVE | 2 | **704.9 mm²** | **12.26 %** | **U_E28 (383.7), U_C (321.2)** |

**3131.0 mm² are classified; the remaining 2617 mm²** is small parts (resistors, caps, diodes)
plus the pour, which no courtyard describes. The image is a placement proposal, not routed
hardware, and it does not claim the removed area can simply be deleted — the outline shrinks
only after the remaining parts are **repacked**.

### Free space, both sides — the only honest area number

`tracker/hardware/tmp_probes/free_rectangles.py` (1 mm raster, maximal rectangle outside every
courtyard):

- top side emptiest rectangle: 23.0 × 32.0 mm = **736 mm²**
- bottom side: 50.0 × 33.0 mm = **1650 mm²**
- **free on BOTH sides: 67.0 × 33.0 mm = 2211 mm²**, at (9.9, 24.9) mm

**That 2211 mm² is the real headroom**, and it says something useful: the board is not
area-limited by small parts — it is limited by the large module reservations (U2 860.9,
U1 396.5, U_E28 383.7, U3 321.2, U_C 321.2 = **2283.5 mm²**, i.e. marginally more than all the
free space). Shrinking the outline therefore means removing reservations, which is §6's
ranking, not moving resistors.

A rectangle is an upper bound: it can span separated regions and ignores antenna volumes,
connector access and thermal gaps. It is a measurement, not a placement.

## 6. Ranked answer, with the numbers behind each rank

| # | action | measured effect | risk |
|---|---|---|---|
| 1 | **0.8 mm laminate at unchanged area** | −8.51 g | bending; see §7 |
| 2 | **Start from `hub_board_f33` (2L, 0.8 mm, 41.25 cm²)** rather than v10 | −15.57 g vs v10 bare | partial board; needs the flight part set |
| 3 | **Remove U_C site (317.6 mm²) and repack** | ≈−0.47 g laminate at 0.8 mm, plus enables outline shrink | none electrically for a 2-radio build |
| 4 | **Drop In2.Cu** (27 segs, 0 pour) | ≈−0.5 g upper bound | 8 nets relocate; must not enlarge the board |
| 5 | **J_PROG header → pogo pads** | ≈57 mm² + connector mass | measure the header, do not guess |
| 6 | **Two-sided placement** | shrinks outline *if* it does; measured per candidate | decoupling/loop/antenna constraints |
| 7 | **Supercap sites (conditional)** | 172.8 mm² | **only after** the energy budget is settled |
| 8 | Four → two layers at unchanged thickness | **≤1.65 g**, and it is the GND plane | not worth doing for mass |

Two corrections to the framing that prompted this:

- **"Halving the thickness halves the board weight" is false as stated.** It halves the
  *laminate*, 17.0 → 8.5 g. The copper (4.76 g) does not follow, and the board is 80.5 % of
  the assembly, not the whole of it: 27.05 → 18.5 g is a 32 % assembly cut, not 50 %.
- **"Two solid 35 µm layers over 72 × 80 contain about 3.6 g" is arithmetically right**
  (57.48 cm² × 2 × 0.0035 cm × 8.96 = 3.60 g) but the board's measured copper is **4.757 g**
  across four partly-poured layers, so the 3.6 g figure is not the saving — it is roughly
  the copper a two-layer version would retain.

## 7. Mechanical: thickness cannot be changed in isolation

This is the constraint the mass table invites you to ignore, so it is stated with citations
rather than opinion. **Every claim below is from a record in this repo, not measured here.**

- **Wing joint — now ADR-092, and NOT coupled to hub thickness.** ADR-046 §4.1/§4.3's
  0.9 mm-slot / 0.6 mm-tab / 0.30 mm-gap numbers are **void**: measured cavity **0.50 mm**,
  measured wing **0.80 mm**, so the gap is **−0.30 mm interference**, and both 0.5 and 0.9 mm
  are below JLCPCB's 1.0 mm NPTH minimum. ADR-092 sets **1.2 mm notch, 0.8 mm tab, +0.40 mm
  nominal, +0.10 mm worst case**.
  **Correction to this document's earlier claim:** the hub's 1.6 → 0.8 mm and the notch gap
  are **independent**. The wing plane is normal to the hub plane, so the wing's 0.8 mm is
  horizontal at the joint while the hub's thickness is vertical (Z). Thinning the hub halves
  the **vertical fillet bite**; it does not narrow the notch. The 0.40 mm gap is invariant to
  hub stackup. The joint still constrains the design — but through **fillet volume and joint
  stiffness**, not through the gap dimension.
- **Wing substrate is already 0.6 mm** (`docs/hardware-design.md` line 14/63, ADR-046). So
  the wing is not the part that can get thinner; the *hub* is. Mixing a 0.8 mm hub with a
  0.6 mm wing tab is a new joint, not a smaller one, and ADR-046 §4.3's gap rationale was
  written for a matched pair.
- **A thinner hub was already considered and gated.** ADR-062 D6 targets **0.4 mm** for
  variant B and explicitly saves ≈2.60 g vs 0.6 mm at B's 61.2 cm² — while recording that
  "a stiffness/stack-up check is **required** before it is frozen … and is **not** done
  here." ADR-055 D4 open item 3 is the same gate. **The repo has already decided thickness is
  a gated change, not a dropdown.**
- **The F33 and the wing sockets are the load path.** J_W1–J_W4 (4 × 67 mm² measured) and the
  tether/string holes H1–H4, HW1–HW4 carry the suspension and wing loads. A 0.8 mm hub under
  a 27 g assembly on a tether is a bending-stiffness question this audit cannot answer.
- **Through-hole retention.** J_HUB_PV and J_W1–J_W4 are THT: barrel length, insertion force
  and pad peel strength all scale with board thickness.

**What is measured vs cited:** the 57.48 cm², 1.60 mm, layer counts, copper masses and
courtyards are measured on `hub_board_v10.kicad_pcb` by the commands at the top. The
0.9 mm slot, 0.6 mm wing substrate, 0.4 mm variant-B target and the stiffness gate are
**citations to ADR-046 / ADR-055 / ADR-062**, not measurements. **No measurement in this
document establishes that any thickness change is mechanically acceptable.**

Order of work, therefore: settle the outline and the part set → re-run this audit on the
candidate → **then** check the socket/tether interfaces against the new thickness and close
the stiffness gate. Do not order 0.8 mm on the strength of a laminate calculation, and do not
cut the arrived boards based on the empty regions in §5 — hidden copper and planes cross
them.

## What this does not establish

Placement feasibility of any outline, bending/vibration margins, thermal behaviour, RF
performance of any repack, connector mass in grams (needs a scale), supercapacitor energy
adequacy, or that v10's routing survives any part removal. The numbers above are mass and
area only, measured on the repository layout — not on a manufactured revision.
