# ADR-153 applied: the base station now carries two LR2021s, and the SX1276 is gone

> **STATUS: PLACEMENT ONLY.** No routing, no netlist, no RF trace. Not orderable.

## Why this change

ADR-153 (PROPOSED) decided that full duplex needs **two** LR2021 transceivers, one held per
direction, because the LR2021 is half-duplex by datasheet. It also retired the SX1276/RFM96W: the
LR2021's LF port already covers 433 MHz, and the SX1276 cannot reach 2.45 GHz at any price.

The base station did not reflect that decision. Measured 2026-12-08, before this change:

```
base_station_routed_final   62.15 x 40.15 = 24.95 cm2, 25 footprints
  U_RADIO   RFM96W_Breakout_Adafruit   7.55 cm2   <- the part ADR-153 retires
  LR2021 sites                          0
```

So the board carried the **retired** radio and **none** of the two the decision requires.

## The measurement that forced the board to grow

Two LR2021 cast modules do not fit on the 62 x 40 outline. Searched over the whole board in four
layouts (side-by-side, stacked, and both rotated) at 1 mm resolution with a 1 mm gap:

```
62.15 x 40.15 = 24.95 cm2   NO position for both
62.15 x 50.00 = 31.07 cm2   FIT: side-by-side at (1.5, 24.5)
72.15 x 40.15 = 28.97 cm2   NO position for both
72.15 x 50.00 = 36.08 cm2   FIT
```

The existing parts occupy `y <= 23.35` on a 40.15 mm board, so the lower band *looks* free — but
the freed `U_RADIO` box is 29.5 mm wide, and two 21.81 mm modules plus a 1 mm gap need **44.6 mm**.
Width was never the constraint; **height** was.

## Result

```
before   62.15 x 40.15 = 24.95 cm2, 25 footprints, RFM96W, 0 LR2021
after    62.15 x 50.00 = 31.07 cm2, 26 footprints, 2 LR2021, no RFM96W

  U_LR1  LoRa2021_Castellated  18 pads   centre (12.40, 32.31)   RFI_LF  433 MHz receive
  U_LR2  LoRa2021_Castellated  18 pads   centre (35.21, 32.31)   RFO_HF 2450 MHz transmit
```

## Two numbers that must be reported separately

ADR-153 §D2 claims the radio change is **-0.73 cm²** (7.55 for the RFM96W vs 6.82 for two LR2021).
That claim is about **radio footprint only and remains true**.

The board grew **+6.12 cm²** (24.95 → 31.07). That is a consequence of routing two parts where one
sat, not a contradiction of ADR-153.

Reporting only one of these numbers would be misleading in opposite directions:
- the -0.73 alone makes the change look free when the board grew 25 %;
- the +6.12 alone makes ADR-153 look like a bad decision when the radio *parts* did get smaller.

## DRC delta — measured against the baseline, not a bare count

```
                                  baseline   after    delta
copper_edge_clearance                   11      11        0
silk_overlap                            10      10        0
silk_edge_clearance                      4       4        0
track_dangling                           2       2        0
lib_footprint_issues                     2       3       +1
silk_over_copper                         0       4       +4
unconnected_items                        0       0        0
```

The **only two deltas are mine**:

- `silk_over_copper` x4 — U_LR2's own silkscreen is clipped by solder mask. **Warning severity,
  cosmetic.** Per the standing rule (silk last, or never — it blocks nothing) this is not fixed
  here.
- `lib_footprint_issues` +1 — the new `LoRa2021` library nickname is not yet registered in this
  project's `fp-lib-table`. A path issue, not a board defect.

Everything else is pre-existing and unchanged. **No new electrical violation**: clearance, shorts,
courtyards and unconnected are all 0, same as baseline.

## What this deliberately does NOT do

- **No RF trace.** ADR-137 stands. The antenna attaches at the module; the pigtails go to the
  modules' own 50 Ω ports.
- **No net assignment.** The two new LR2021s have 18 pads each and **0 netted**. The schematic does
  not yet carry two LR2021 symbols, so there is no netlist to bind to. Placing them with
  unassigned pads is honest about the state — and `rf_handoff.py --readiness` already blocks on an
  unwired radio, so this cannot be mistaken for progress past the gate.
- **No routing.** The 445 existing tracks belong to the pre-ADR-153 placement; none of them reach
  the new modules. This board needs a re-route before it means anything electrically.

## Reproduce

```
PYTHONPATH=/usr/lib/python3/dist-packages /usr/bin/python3 \
  docs/analysis/base-station-adr149/apply_adr153.py

kicad-cli pcb drc --severity-all --format json \
  -o /tmp/a153.json \
  docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb
```

## What would change this answer

- **A narrower LR2021 module** would let both fit on the 40 mm outline and remove the +6.12 cm².
  No such variant is verified in this repo.
- **A stacked layout** fits at 50 mm as well; side-by-side was chosen because it puts both
  modules' RF edges (pins 9/10) toward the board edge, which is where the pigtails must land.
```
