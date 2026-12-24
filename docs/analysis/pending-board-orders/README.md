# Pending balloon PCB orders — measured inventory

2026-12-12, read-only board/code audit at `d4475a5fb6ce570998b5f114812538fbdbf48b04`. **No intended new system board is unconditionally released for ordering.** Solar interconnect v1 is the closest fabrication candidate; manufacturer acceptance and release verification remain. No uploads, orders, board/code edits or generator overwrites were performed.

## Current-tree proof and limits

`git fetch origin` succeeded (GC/unreachable-object warning only). `git rev-parse --abbrev-ref HEAD` → `HEAD`; `git rev-parse HEAD origin/master` returned the full SHA above twice; `git rev-list --left-right --count HEAD...origin/master` → `0 0`. `python3 scripts/param_ssot_check.py` → PASS / exit 0. Read AGENTS, roadmap, ADR and fab records, then checked actual implementation. Pre-existing unrelated edits to `tests/test_netlist_pad_map.py`, `tracker/hardware/netlist_pad_map.py`, and `docs/analysis/control-endpoint-visual/` were preserved. The v11 pad-map measurement used the **committed HEAD checker copied to scratch**, not those live edits.

This is inventory, not release certification. Fresh native checks are as-saved, not refilled, and do not imply schematic/PCB parity or physical qualification. No current stock, price or manufacturer account/order query was made. “No order evidence found” means repository evidence only. Full detail and reproduction commands: [base/pressure](base-pressure.md), [ancillary](ancillary.md), and v11 evidence below.

## Complete named checklist: do not count snapshots as separate boards

| Named board/function | Intended revision versus artifact | Pending/order disposition | Next executable work; fabrication vs assembly |
|---|---|---|---|
| **1. Flight hub v11** | `schematics/flight_board/v11_flight.kicad_sch` + `.net` exist, 101 schematic components. `hub_board_v11_stage1.kicad_pcb` exists but is a 49-footprint inherited-v10 diode-placement snapshot, **not the 101-part design**. | Pending; no v11 order evidence. Old “no board/no schematic” prose is false; “complete v11 PCB” is also false. | Repair physical pad map and tied regulator outputs; resolve remaining schematic/safety/interface choices, ERC and parity; generate complete placement, obtain required placement approval, route. Fabrication blocked by design mismatch/DRC; assembly additionally needs final population, parts/sourceability, BOM/CPL and qualification. |
| **2. Solar-cell connector / per-wing bypass interconnect v1** | Native schematic, netlist and `wing_interconnect/wing_interconnect_v1.kicad_pcb`; ZIP exists. | Pending fabrication candidate; no order evidence. Fresh DRC **0 violations / 0 opens**. | Verify thin-board fabrication acceptance and reproduce source/package parity. Assembly-only blockers: diode rotation/model and small thin-board PCBA capability. Bare boards plus hand-fit avoids those assembly blockers, **not** manufacturer thin-board requirements. |
| **3. Combined base-station radio/controller + inflator** | ADR-150/155/156 combined S3 revision; `base_station/gen_base_station_netlist_v2.py` + `base_station_v2.net` exist. **No v2 native schematic or PCB**. RP2040 v1/analysis boards are superseded. | Pending design/integration; no order evidence. Corrected regulator source tests **6 passed**, not corrected legacy copper. | Capture native v2 schematic, complete real MCU/control/programming endpoints, exact small/F33 alternatives and radio assembly interfaces, external Ethernet MAC+PHY if selected, pressure/actuation/power integration. Fabrication blocked before routing. Assembly needs final qualified identities/population/BOM/CPL later. |
| **4. Separate pre-stretch controller / pressure-core-derived board** | ADR-156 keeps pre-stretch separate. `pressure-controller-core/core.kicad_sch`, `core.xml`, `generate.py` and `routing/batch6.kicad_pcb` exist. Core is sensing/USB/buck hardware, not full actuator board. | Pending. Fresh DRC **28 opens + 1 footprint mismatch**; actual core export has **0/7 actuator roles**. | Finish core copper and schematic parity; implement independently effective shutdown and actuator power/driver; retain inhibited actuation pending pressure/relief qualification. Fabrication and safety/design blockers, not just missing assembly CSVs. Do not separately count compact/twosided/coupon/batch snapshots. |
| **5. Power-management board / companion boundary** | Function is in scope; no dedicated accepted companion revision/schematic/PCB established. ADR-156 permits integration; split study is not a decision. | Pending architecture scope, **not yet an additional distinct JLC board**. | Resolve ground combined-board versus flight-companion boundary, then create the required design only if separate hardware is adopted. No assembly package can precede this. |
| **6. Ground-station AZ/EL tracker controller / encoder interfaces** | SatNOGS adaptation and firmware/interfaces exist; no selected custom controller PCB revision. Both axes require output-shaft absolute feedback (ADR-160). | Pending integration/procurement boundary, no order evidence. | Choose bought controller/modules versus custom PCB, sensor/magnet/bus interfaces, independent limits and disable; test bounded dry-run before physical qualification. Two encoder functions do not imply two custom board orders. |
| **7. Auto-BOOTSEL programming interposer** | Routed `auto_bootsel/auto-bootsel-interposer.kicad_pcb`; `-placed` is its 9-open snapshot, not another design. | Optional legacy program scope, not reconfirmed in latest order request; no order evidence. Fresh routed DRC **0/0**. | Reconfirm need for C3→RP2040 recovery hardware, target contacts/population and physical behavior; only then full release checks and Gerber/BOM/CPL. DRC alone is not order approval. |

Paths in the table are relative to `tracker/hardware/` unless explicit.

### Explicitly excluded from default new order count

- **Flight hub v10: already ordered**, tag `v10-order-placed-2026-11-10`; double-sided package `docs/fab/v10-order-double-sided/v10-jlcpcb-upload.zip`, repository annotation records 10 boards / 23 placements. Current ZIP SHA256 matches annotation `e7d3ce548eaf7671d58ca0791cbfa89570a7eb58cb8143f8e86adaf821837044`. Preserve purchased bytes; this does not prove a separate solar order.
- **Wing carrier v9 / full FR4 carrier: superseded by foam-wing decision**, ADR-117/130; small interconnect remains required. Existing carrier ZIP is historical, not a pending new order authorization.
- **QO-100 receive-only injection/receiver chain: planned equipment, not an established custom PCB.** No transmission/purchase approval inferred; bought interfaces may satisfy it.
- Legacy hub v1/v2/F33/v9, RP2040 base-station snapshots, test coupons and analysis/route trials are not additional production revisions.

## Flight v11 — actual implementation and fresh checks

Source generators: `tracker/hardware/schematics/flight_board/build_v11_sch.py`, `tracker/hardware/build_v11_cut.py`, `tracker/hardware/build_v11_board.py`; records `v11_cut_channels.json`, `v11_analog_channels.json`, `v11_board_stage1.json`; schematic/netlist under `schematics/flight_board/`.

Fresh exported schematic XML (`v11-fresh.xml`) contains **101 components**, including two ADS1115, four SN74LVC1G373 latches, four AO3400A FETs, four 100-ohm gate resistors, four 100k pulldowns, four 100m shunts and decoder. **These parts/values are selected and implemented in the schematic**; old “cut driver/resistor values unselected” is not current. A MCP23017 is not in this actual component list; GPIO-expander integration remains to reconcile against the owning design. The hub-PV input remains a prose placeholder in the schematic. Cut record still explicitly withholds actuation authorization and records missing independent arming/on-time bounds and unqualified supply-off/startup behavior; no physical wire qualification was performed.

The PCB instead has **49 footprints, 730 track segments and 52 vias**, four old three-net cut placeholders, no new ADC/FET/shunt population, and legacy U_E28 rather than schematic U_LORA1280. Its builder literally loads `hub_board_v10.kicad_pcb`, moves four diodes and saves; it **does not consume the 101-component netlist to implement its circuitry**. The record's claim “97 of 101 components at v10 positions” must not be repeated as a board census. Stage-1 board SHA256: `09ae5819fa76e3c338461b204d5f373f9e17df0de6a52aeef78bf6352b578309`.

Fresh execution:

| Check | Result | Scope |
|---|---|---|
| `kicad-cli sch erc --format json --severity-all --exit-code-violations -o docs/analysis/pending-board-orders/v11-sch.json tracker/hardware/schematics/flight_board/v11_flight.kicad_sch` | exit **5**, **9 violations**: 5 label_dangling, 2 power_pin_not_driven, 2 pin_not_driven | Actual sheet is loadable but not ERC-clean. |
| `kicad-cli sch export netlist --format kicadxml -o docs/analysis/pending-board-orders/v11-fresh.xml <same schematic>` | exit **0**, 101 components; annotation warning emitted | Confirms actual implementation, not release validity. |
| `kicad-cli pcb drc --format json --severity-all --exit-code-violations -o docs/analysis/pending-board-orders/v11-pcb.json tracker/hardware/hub_board_v11_stage1.kicad_pcb` | exit **5**, **81 open records**, **69 violations** | 18 copper-edge, 15 silk overlap, 11 footprint mismatch, 10 silk-over-copper, 8 library issues, 5 courtyard overlaps, 1 silk-edge, 1 dangling track. No claim these are 81 distinct physical gaps. |
| Committed `netlist_pad_map.py --netlist tracker/hardware/schematics/flight_board/v11_flight.net` | exit **1**, **11 defects**; full output `v11-pad-map.txt` | Four Kelvin symbols name nonexistent pads 3/4 on two-pad 2512 footprints (8 defects); U3/U_C assigned counts differ from table; their VTCXO regulator outputs tied together (1 net defect). Fix physical implementation before layout. |
| `python3 tracker/hardware/test_v11_cut_channels.py --self-test` | exit **0**, four poisoned cases rejected | Only negative-control exercise, **not full circuit acceptance**. Full cut/ADC gates were not run because their determinism stages regenerate the live schematic; read-only scope prohibits that. Run them in a disposable copy next. |

Do not repeat `V11-VERDICT.md`'s assertion that unused RF castellation pads necessarily require carrier RF routing: module-owned connectors and accepted RF boundary must be verified by exact assembly identity, not pad count. Nor does its old “finish 81 nets” proposal close the missing 52 schematic components.

## Release work order

1. Close schematic/physical pad-map defects and reconcile intended board boundaries; never route a superseded artifact.
2. Exercise generators/gates in disposable copies, compare emitted schematic/netlist/PCB and pin/pad/population parity; obtain placement sign-off where required.
3. Route complete designs and run native ERC/DRC plus project gates, with reproducible evidence.
4. Verify bare fabrication capabilities separately from PCBA constraints; reconcile fitted/hand-fit/DNP population, live buyable parts, BOM/CPL and source-to-package hashes.
5. Operator review and explicit upload/order authority remain required. This inventory makes no purchasing decision.
