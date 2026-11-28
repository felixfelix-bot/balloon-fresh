# PROOF: Chip-Level Placement Gate R1

**Board:** `tracker/hardware/output/chip_level_42x38/hub_chip_level_42x38_placed.kicad_pcb`
**SHA256:** `93279758649ae1643e3d1210f25679ab5c53d94c960650ecab2b90b193f2a923`
**Outline:** 42.05 × 37.99 mm = 15.97 cm² (operative, `docs/analysis/hub-operative-outline.md`)
**Date:** 2026-11-28
**Branch:** `pr/chip-level-placement`

---

## 1. Placement Table

| Ref | Part | X (mm) | Y (mm) | W (mm) | H (mm) | Side | Rot |
|-----|------|--------|--------|--------|--------|------|-----|
| U2 | LoRa2021F33-2G4 | 21.02 | 12.04 | 39.65 | 21.69 | Front | 0° |
| U3 | MAX-M10S | 6.25 | 29.24 | 10.10 | 9.70 | Front | 0° |
| U4 | MS5611-01BA03 | 37.30 | 26.89 | 3.00 | 5.00 | Front | 0° |
| J1 | SMA-433 | 27.93 | 34.49 | 3.25 | 7.00 | Front | 0° |
| J2 | SMA-2G4 | 32.67 | 34.49 | 3.25 | 7.00 | Front | 0° |
| U1 | RP2040-Zero | 12.95 | 10.35 | 23.50 | 18.00 | Back | 180° |
| U | ESP32-C3-MINI-1 | 32.80 | 9.50 | 13.20 | 16.60 | Back | 180° |
| C_CAP1 | SCC 3.3F radial | 6.50 | 31.49 | 10.59 | 10.59 | Back | 0° |
| C_CAP2 | SCC 3.3F radial | 18.59 | 31.49 | 10.59 | 10.59 | Back | 0° |

Virtual regions (no pads):
- Power chain: front, x=12.80..24.80, y=24.39..29.39 (12.0 × 5.0 mm)
- Passives: back, x=1.20..21.20, y=20.70..24.70 (20.0 × 4.0 mm)

---

## 2. Assertion Results

All assertions run by `python3 tracker/hardware/output/chip_level_42x38/assert_placement.py`.

| Assertion | Result | Details |
|-----------|--------|---------|
| 1a. Pad overlaps per side | **PASS** | Front: 0, Back: 0 |
| 1b. Courtyard overlaps per side | **PASS** | 0 overlaps (body + 0.25 mm margin) |
| 2. Nothing outside Edge.Cuts except SMA | **PASS** | 0 non-SMA parts outside |
| 3. No part under THT pad land | **PASS** | 4 THT pads (C_CAP1/2), 0 violations |
| 4. Height per side ≤ 37.99 mm | **PASS** | Front: 36.79 mm, Back: 35.59 mm |

---

## 3. DRC Report

Command:
```bash
cd tracker/hardware/output/chip_level_42x38
kicad-cli pcb drc --format json --output drc_report.json hub_chip_level_42x38_placed.kicad_pcb
```

Raw output: `Found 29 violations, Found 0 unconnected items`

### Hard Failures (0)
- `clearance`: 0
- `shorting_items`: 0
- `copper_edge_clearance`: 0 (fixed by RP2040 +0.15 mm move)
- `unconnected_items`: 0

### Cosmetic / Expected (29 total)

| Type | Count | Notes |
|------|-------|-------|
| `silk_over_copper` | 14 | Silkscreen clipped by solder mask. Cosmetic; ADR-120 R4 silk gate is a separate pass. |
| `lib_footprint_issues` | 8 | `chip_level` library not in fp-lib-table. Expected for a standalone placement file. |
| `silk_edge_clearance` | 4 | Silkscreen near board edge. Cosmetic; SMA bodies straddle by design. |
| `nonmirrored_text_on_back_layer` | 3 | Back-layer text not mirrored. Cosmetic; will be fixed in silk pass. |

---

## 4. DIFF vs Study

| Part | Study Position | Placed Position | Delta | Reason |
|------|---------------|-----------------|-------|--------|
| U1 (RP2040-Zero) | (12.95, 10.20) | (12.95, 10.35) | +0.15 mm Y | Castellated pads extend 0.85 mm beyond the 18.0 mm body. With rot=180, bottom pads landed at absolute y=1.20, pad edge at y=0.35, violating the 0.50 mm copper edge clearance rule. Moved up 0.15 mm so pad edge sits at y=0.50. No other part affected (ESP32 x-range does not overlap RP2040). |

No other parts moved. All other placements match the study exactly.

---

## 5. Open Items (flagged for gate review)

1. **RF corridor depth bounded 4–12 mm, not determined.** PR #589 measured RF pads occupy ~5.9 mm of the 39.65 mm module at one end. No datasheet keep-out exists. This is a reservation to size from the real antenna, not a rule.
2. **Module pad-to-edge 1.90 mm vs project precedent 9.00 mm.** The F33's tightest pad on v11 is 9.00 mm from a board edge. We are placing at 1.90 mm — a 4.7× tightening on a +33 dBm PA with the antenna at that same end. An "0 overlaps" gate cannot see this risk. Flagged explicitly per manager instruction.
3. **0.4 mm 4-layer manufacturability unverified.** Quote 0.6 mm until proven.
4. **Supercap stands 20 mm tall.** Tallest part on the board by a wide margin (F33 ≈ 3 mm). Enclosure constraint; radial-lead case only, cannot lay down.
5. **No stiffener island layer.** Flex was rejected for this part set (`hub-chip-level-floor.md`); thin rigid FR-4 is recommended. No island layer appears in this board.

---

## 6. Renders

- `render_front.png` — front-side 3D render (kicad-cli pcb render --side top)
- `render_back.png` — back-side 3D render (kicad-cli pcb render --side bottom)

Both renders are from the committed board file. No routing exists (ADR-120 R3 placement-only gate).

---

## 7. Reproduce

```bash
# Build board
/usr/bin/python3 tracker/hardware/output/chip_level_41x34/build_hub_chip_level.py

# Assertions
python3 tracker/hardware/output/chip_level_42x38/assert_placement.py

# DRC
cd tracker/hardware/output/chip_level_42x38
kicad-cli pcb drc --format json --output drc_report.json hub_chip_level_42x38_placed.kicad_pcb

# Renders
kicad-cli pcb render --side top --output render_front.png hub_chip_level_42x38_placed.kicad_pcb
kicad-cli pcb render --side bottom --output render_back.png hub_chip_level_42x38_placed.kicad_pcb
```
