# Pending orders: base station, pressure/pre-stretch and power

Read-only inventory at **d4475a5f**, 2026-12-12. No board/code edits, uploads or orders. Measurements below use the committed board bytes and KiCad/pcbnew **9.0.9**; fresh DRC is as-saved (no refill). Source tests generated only into their throwaway directory. Existing unrelated working-tree modifications were left untouched.

## Decision versus implemented artifact

| Scope | Intended revision | Implemented now | Order verdict / next dependency |
|---|---|---|---|
| Base station + inflator | ADR-150 D1 plus ADR-155/156: one ESP32-S3-WROOM-1U, pressure/inflation and radio on one PCB; ADR-153 dual LR2021; ADR-159 Ethernet modem/tracker interface | `tracker/hardware/base_station/gen_base_station_netlist_v2.py` and `base_station_v2.net`: **25 components**, S3, two LoRa2021 modules, corrected fixed-5 V TPS62163 and separate MCU/radio 3.3 V LDOs. **No v2 native schematic or v2 PCB exists.** | **Design/integration gap, not just routing.** Complete native schematic, host/programming interfaces, qualified radio assembly identity, Ethernet MAC+PHY, pressure/actuation integration and pin budget before fresh layout. |
| Pressure controller core | Dual-MS5611 differential sensing, S3, USB and 3.3 V buck; building block, not a complete inflator/pre-stretch actuator | `pressure-controller-core/core.kicad_sch`, `core.xml`, `generate.py`; routed candidate `routing/batch6.kicad_pcb`: **26 footprints, 136 segments, 5 vias**, 2 layers | **Not fabrication-ready: 28 opens.** Also no actuator circuit. Finish core routing/qualification, then reconcile with combined-board architecture rather than buying this as the complete combined board. |
| Pre-stretch | ADR-156 keeps separate; ADR-088 differential-pressure qualification required | Pressure firmware/contract under `tools/balloon_pressure_test/`; `docs/prestretch/actuation-status.json` explicitly `not_ready`, `safe_to_arm: false` | **No qualified pre-stretch release.** Fresh exported core has **0/7 required actuator roles**. Hardware cutoff, pump driver/power and pressure qualification remain necessary. |
| Power management | ADR-156 §4: merge into combined board if outline absorbs it; separate companion remains a proposal | No dedicated power-board schematic, PCB or generator found. `docs/analysis/power-companion-board-split.md` explicitly says consultant analysis, not a decision; `split_power_companion.py` is an analysis tool | **Architecture/design gap.** Decide whether this is ground-system shared power or flight-hub companion, record boundary and implement schematic/PCB before counting it as a separate order. `output/v_c3_flight_rf_power.kicad_pcb` is a flight layout, not evidence of a dedicated power companion. |

Paths in the table without a prefix are under `tracker/hardware/`.

## Base station: corrected source does not repair the legacy copper

Fresh `python3 tracker/hardware/base_station/test_regulator_pinmap_v2.py`: **6 tests passed**, checking source, scratch-emitted netlist and committed v2 netlist against the TI map. The source correction is real; do not repeat the old “regulator undecided” statement in ADR-156 as current status.

Actual v2 U_REG: pads **1 GND, 2 VIN_PROT, 3 REG_EN, 4 GND, 5 REG_FB, 6 +5V_PCBA, 7 REG_SW, 8 REG_PG, 9 GND**; R_FB1 is 0 Ω to GND, not an adjustable divider. Generator explicitly omits Ethernet (unselected) and SX1280 (flight-board role). ADR-159's corrected text retracts the S3 native-MAC/RMII premise: a PHY alone is insufficient.

Artifact existence checked with `git ls-files` and filesystem search: only `base_station_v1.kicad_sch` exists. Its MCU remains RP2040; `gen_base_station_schematic.py` targets that v1 schematic and its symbol mapping remains RP2040. A v2 netlist is **not** a v2 schematic.

V2 netlist also exposes unfinished interfaces: `MCU_TX` and `MCU_RX` each terminate only at J_SWD, while USB_DP/USB_DN each terminate only at U_MCU (no USB connector). I2C_SCL/I2C_SDA and PPS_IN are also single-ended. Thus a source pin-map PASS is not a functional programming/host-interface claim. The generator's `VIN_GS 9-18V input` label also exceeds its own TPS62163 `3-17V` operating description; reconcile input limits/protection before release.

Fresh pcbnew census (dimensions are Edge.Cuts bounding boxes including stroke, not nominal cut-centre dimensions):

| Legacy artifact | Edge bbox mm | Layers | Footprints | Segments / vias | U_REG condition |
|---|---:|---:|---:|---:|---|
| `docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb` | 62.15 × 40.15 | 4 | 23 | 390 / 46 | TPS62163 value but **6 wrong pad assignments** |
| `docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb` | 62.15 × 50.00 | 4 | 24 | 389 / 45 | Same **6 wrong assignments** |
| `tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb` | 70.15 × 50.15 | 4 | 44 | 0 / 0 | TPS62162 value on claimed 5 V rail, **7 wrong assignments** |

All three still carry **RP2040**, not the intended S3. On the first two, actual U_REG pads 1/2/3/5/6/7 are `VIN_GS_PROT / GND / REG_SW / +5V_PCBA / GND / REG_EN`; on the third pad 4 is additionally REG_FB instead of GND. These agree with `tracker/hardware/regulator_pad_map_ledger.json`'s known-defective entries. Ledger allowance is not release approval. **All three are superseded/non-orderable; do not polish their routing as the new revision.** No new DRC run was needed to establish those design blockers.

## Pressure batch6: fresh native measurement

Board SHA-256: `1749eda03ac89f1d3d8d32c40758cdc68b58a7126513b61daa134ee4c5ce15c6`.
Nominal outline **65 × 50 mm**; measured Edge.Cuts bbox **65.05 × 50.05 mm**. Actual parts: U1 ESP32-S3-WROOM-1 (not the combined-board -1U), U2 TPS62160DSGR adjustable buck, U3/U4 MS5611-01BA03. This is not a newly invented missing schematic: native sensing/power circuitry and partial copper already exist.

Command from `tracker/hardware/pressure-controller-core/routing/`:

```sh
kicad-cli pcb drc --format json --severity-all --exit-code-violations \
  -o /home/c08r4d0r/.hermes/cache/scratch/pending-pressure-batch6-drc.json batch6.kicad_pcb
```

Result **exit 5: 1 violation (`lib_footprint_mismatch`), 28 unconnected items**. No shorting, clearance or keepout-breach records in this run. Opens by net: **+3V3 13, EN 4, USB5V 4, BOOT 3, USB_DN_CONN 2, BUCK_SW 1, GND 1**. Counts are native open records, not an asserted count of independent physical gaps. The routing manifest currently stops at batch5/rejected-cc; it does not hash-bind batch6. Do not cite that manifest as batch6 acceptance evidence.

Fresh `kicad-cli sch export netlist --format kicadxml` to scratch succeeded. `scripts/check_prestretch_actuator_presence.py` against that fresh XML returned **BLOCKED, exit 1**, 26 components, **0/7 roles**: F_PUMP, K_CUTOFF, J_PUMP, Q_PUMP, R_PD, R_GATE, D_PUMP all absent. `scripts/check_prestretch_readiness.py --require-ready` likewise blocked. These role names are a structural checker contract, not selected production parts.

Remaining qualification stated by the actual core supply design: biased capacitance/ripple, thermal soak, startup/load-step performance, valid Type-C current permission/inrush, connector/ESD validation and physical USB tests. No physical qualification was performed in this inventory. Complete actuator circuit, independently effective shutdown and physical pressure/relief qualification cannot be inferred from sensing-core tests.

## Evidence boundaries

Only this report is added to the repository. Scratch outputs are the native batch6 DRC and fresh core XML named above. No generators were run against repository outputs; no native board refill or saved copper changes occurred. Stock, assembly BOM/CPL, fabrication packaging and purchase quantities were not validated because every scoped intended revision has an upstream design/routing/qualification blocker.
