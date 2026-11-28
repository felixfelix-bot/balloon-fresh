# Area reduction: the Rung ladder, corrected

> **STATUS: ANALYSIS, NOT A DECISION RECORD.** No outline frozen, nothing ordered.
> Supersedes the Rung figures in the previous pass, which had a **mm²/cm² unit
> bug** and used **guessed outlines** for the figure panels.

---

## 0. Headline

**Rung 2 as quoted (41.9 × 35.0 = 14.66 cm²) does not close.** It fails on three
independent counts, each sufficient on its own:

1. **92 % required part density.** Parts sum 13.51 cm² into 14.66 cm². Mixed
   rectangular parts with 1.5 mm routing gaps do not reach 92 %; ~68 % is the
   best measured on a free outline, ~75 % is aggressive.
2. **The supercap has no room.** With the module taking 21.12 mm of the 35.0 mm
   height, the second row is 13.88 mm and the 6 × 6 mm supercap does not fit
   alongside the other three parts.
3. **The C3-MINI does not fit vertically either.** Two rows need
   `1.2 + 21.12 + 1.5 + 13.20 + 1.2 = 38.22 mm` against a 35.0 mm outline —
   **short by 3.22 mm**.

**The honest outline for this part set is 45.12 × 38.22 mm = 17.24 cm².**

That is still a genuine result: **17.24 cm² is 66 % below the current 57.75 cm²**
and **14 % below v1's 20.14 cm²**. But it is not 14.66, and the difference matters
because 14.66 was the number the decision was going to be made on.

## 1. How 45.12 × 38.22 is derived

**Width is pinned by the module plus its rigid margin.**
The F33 is 39.12 mm wide. The same pass states the island needs "39 × 21 plus
≥ 3 mm margin" — that is **45.12 mm**, and it directly contradicts the 41.9 mm
outline it was quoted with. Honouring the margin:

```
width = 39.12 + 2 × 3.0 = 45.12 mm
```

**Height is two full rows with real edge margins.**

```
height = EDGE 1.2 + F33 21.12 + GAP 1.5 + C3-MINI 13.20 + EDGE 1.2 = 38.22 mm
```

The quoted 35.0 mm omitted the second edge margin and the inter-row gap.

**Second-row width check** (interior = 45.12 − 2×1.2 = 42.72 mm):

| Parts | Width needed |
|---|---|
| C3-MINI 16.60 + M10S 10.10 + MS5611 5.00 + supercap 6.00 + 3 gaps | **42.20 mm** → fits |
| …plus TPS7A02 2.50 + one more gap | 46.20 mm → **overflows by 3.48 mm** |

So **the 2.5 × 2.5 mm regulator and its decoupling must go on the back side.**
That is not a compromise — a 2.5 mm regulator is exactly the part AGENTS.md §1b
point 2 names as safe to move to B.Cu.

## 2. The corrected ladder

| Rung | Outline | Area | vs current | Closes? |
|---|---|---|---|---|
| current v11 | 72.1 × 80.1 | 57.75 cm² | — | as built |
| v1 as built | 50.15 × 40.15 | 20.14 cm² | −65 % | as built, one face |
| **Rung 2 as quoted** | 41.9 × 35.0 | 14.66 cm² | −75 % | **NO — 3 failures** |
| **Rung 2 corrected** | **45.12 × 38.22** | **17.24 cm²** | **−70 %** | **yes**, TPS7A02 on back |

Rung 1 (two-sided, dev boards kept) bought almost nothing — 19.86 cm² against
v1's 20.14 — because the dev-board sockets are the height constraint. Rung 3
(drop the RP2040) buys **no area at all**: width stays pinned at the module and
height stays at two rows. **RP2040 is not the area problem**, which matches the
earlier finding.

## 3. Mass

Polyimide 0.2 mm 4-layer at 0.0975 g/cm² bare, stiffener 0.4 mm FR-4 + adhesive
at 0.079 g/cm². Recompute with the corrected areas:

| Outline | Bare polyimide | Stiffener (~35 % of area) | Total |
|---|---|---|---|
| v1 20.14 cm² | 1.96 g | 1.05 g | 3.01 g |
| Rung 2 corrected 17.24 cm² | 1.68 g | 0.90 g | **2.58 g** |

Against **19.6 g** for 1.6 mm FR-4 at 57.75 cm². The mass win is real and large,
and it is mostly the substrate.

**Stiffener at chip level:** the F33 island is 8.26 cm² and is **70 % of every
stiffener budget** at chip level. Total rigid area lands ~11.9 cm², versus 13.3
on v1 — so moving to chip-level parts *shrinks* the stiffener, which is what makes
Rung 2 better on mass than Rung 1 despite both being two-sided.

## 4. What must not shrink

- **F33 rigid island**: 39.12 × 21.12 mm plus margin. Unavoidable, and it sets
  the width.
- **Antenna volumes past the outline** — both RF launches.
- **Through-hole keep-outs** — flex bend zones.

Those three, not layout cleverness, set the floor. Which is why Rung 3's
RP2040 removal changes nothing.

## 5. The decision this forces

Rung 2 requires **giving up three sockets**, and that is a fab/assembly change,
not a layout change:

| Change | From | To |
|---|---|---|
| Barometer | GY-63 breakout 18 × 14 | bare MS5611-01BA03 5 × 3 |
| GNSS | breakout 19 × 13 | bare MAX-M10S 9.7 × 10.1 |
| MCU | ESP32-C3 dev board + 2×8 socket 22.5 × 18 | C3-MINI-1 module 13.2 × 16.6 |
| Supercap | THT 1F 5.5V | SMD |

Bare QFN barometer and a module antenna are real assembly complexity. **That is
the actual decision, and it is not mine to make** — but the area case is now
correctly stated: 17.24 cm², not 14.66.

## 6. Figure

`~/reports/balloon-next-gen/rung2_corrected.png` — three panels:

- **A** v1 as built, measured from `hub_board_v1_4layer.kicad_pcb`
- **B** Rung 2 as quoted, with the overflowing parts drawn to scale in red
- **C** Rung 2 corrected at 45.12 × 38.22, everything inside, TPS7A02 grey/back

The earlier figure's panels B–E were drawn at **guessed** outlines (46 × 36,
42 × 34) and their mass labels followed those guesses. This replaces it.

## 7. Correction record

| Claim | Status |
|---|---|
| "Rung 2 = 41.9 × 35.0 = 14.66 cm²" | **does not close** — 92 % density, supercap, C3 height |
| "3 mm island margin" + "41.9 mm outline" | **mutually exclusive** — margin needs 45.12 |
| "Rung 2 honouring margin = 45.12 × 35.52 = 16.03" | **still wrong** — omitted edge margin and row gap; correct is 38.22 mm tall |
| "Rung 1 = 19.86 cm², barely a win" | **holds**, verified |
| "Rung 3 = no area gain, RP2040 not the problem" | **holds**, verified |
| "F33 island is 70 % of stiffener budget" | **holds** — 8.26 of ~11.9 cm² |
| v1 = 50.15 × 40.15, 20.14 cm², one face, 30 parts, body sum 9.05 cm² (45 %) | **holds**, measured |
| Mass numbers with mm²/cm² unit bug | **replaced** by §3 |
