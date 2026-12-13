# Ancillary PCB order inventory — 2026-12-12

## Scope and provenance

Read-only inventory of wing solar interconnect, historic wing carrier, auto-BOOTSEL programming interposer, tracker controller and adjacent roadmap items. No board, code, rules, generators or release packages changed. This file is the only authored repository change in this pass. Existing unrelated changes in `tests/test_netlist_pad_map.py`, `tracker/hardware/netlist_pad_map.py` and `docs/analysis/control-endpoint-visual/` were left alone.

Fresh `git fetch origin --quiet` succeeded (repository GC/unreachable-object warning only). Verification:

```text
git rev-parse --abbrev-ref HEAD: HEAD
git rev-parse HEAD origin/master:
d4475a5fb6ce570998b5f114812538fbdbf48b04
d4475a5fb6ce570998b5f114812538fbdbf48b04
git rev-list --left-right --count HEAD...origin/master: 0 0
python3 scripts/param_ssot_check.py: PASS, exit 0
```

Loaded `pcb-order-readiness` and `pcb-routing-validation` skills. Search covered tracked PCB paths, order/fab records, ADRs, program manifest, hardware delivery roadmap and tracker adoption records. “No order evidence found” is not proof that no private/off-repository purchase occurred. Package existence and an order sheet are not paid-order evidence.

## Named disposition list

| Item / intended revision | Purchase evidence and disposition | Actual artifact / known validation | What is still needed |
|---|---|---|---|
| **Solar-cell connector / per-wing bypass interconnect v1** | **Pending candidate; no placed-order evidence found.** Specifically named in the November four-board request. Not the v9 carrier. | `tracker/hardware/wing_interconnect/wing_interconnect_v1.kicad_pcb`; corresponding schematic and `.net` under `tracker/hardware/schematics/wing_interconnect/`; existing `docs/fab/wing-order/interconnect-jlcpcb-upload.zip`. Fresh native DRC **0 violations / 0 opens**. 7 footprints, **32 segments + 2 vias**. | Bare-PCB path remains subject to **manufacturer thin-board review/acceptance**. Assembly remains blocked by diode placement-model correspondence and 0.4 mm/small-board assembly capability. First-article diode polarity, per-wing electrical and mechanical tests remain physical gates. No fresh ERC or schematic parity validation in this pass. |
| **Wing carrier v9 / FR4 solar carrier** | **Historic, superseded carrier; exclude from new batch unless explicitly reinstated.** October survey says “not ordered”; no later purchase evidence found. | `tracker/hardware/wing_board/wing_board_v9.kicad_pcb`; surviving `carrier-jlcpcb-upload.zip` does not revive its design authority. Fresh DRC **0 errors, 37 warnings, 0 opens**; 15 footprints, 20 segments + 8 vias. | ADR-117 accepted foam carrier; ADR-130 explicitly retires the FR4 spine/ribs carrier (ADR-130 is marked proposed, but implements accepted ADR-117). Current foam wing still needs the **small interconnect v1 above**, not this long carrier. |
| **Auto-BOOTSEL interposer, routed unnumbered revision** | **Legacy bench/programming aid; no placed-order evidence found.** Named in program board manifest, but not in the later four-board order request. Retain as optional/pending-scope item, not an automatically required new flight PCB. | `tracker/hardware/auto_bootsel/auto-bootsel-interposer.kicad_pcb`: 14 footprints, 9 segments, 0 vias; fresh native DRC **0 violations / 0 opens**. `auto-bootsel-interposer-placed.kicad_pcb` is the alternative **unrouted** placement snapshot: 0 segments, **9 opens**, not a second board to buy. | Reconfirm need for the legacy ESP32-C3 → RP2040 recovery setup; verify exact target button-pad contract and population (R1/R2 0-ohm fitted; R3/R4 ground links DNP). No release Gerber/BOM/CPL order bundle found for this board. Native DRC does not qualify its physical recovery behaviour or authorize procurement. |
| **Ground-station AZ/EL tracker controller / encoder interfaces** | **Required function, design/integration pending; no selected custom PCB revision and no placed-order evidence found.** | Current adoption basis is SatNOGS v3 mechanics/Easycomm controller boundary, not a finished in-repo controller PCB. Complete tracked PCB-path inventory found no antenna/rotator controller board. Existing host and legacy stepper firmware live in `tracker/ground-station/antenna-tracker/`. | Resolve subordinate-controller architecture/logic levels/motor disable; both output shafts require absolute encoders, independent homing/limits, and sensor bus/address solution. Determine bought-controller versus custom-board boundary **before counting another JLC design**. Physical load, power-loss holding, stop, wind and feedback acceptance remain open. |
| **Tracker output-axis encoder daughterboards** | **Required sensing, not yet established as two custom PCB designs.** | ADR-160 and tracker roadmap require one output-shaft absolute encoder per axis; part/magnet/bus/interface qualification remains open. | Select actual sensors and whether modules or a custom interface are needed. Do not equate two required encoders with two pending fabrication orders. |
| **QO-100 receive-only DC injection / bias tee / receiver interfaces** | **Planned receive-chain equipment, not an identified pending custom PCB. No order authorized by roadmap.** | `docs/analysis/HARDWARE-DELIVERY-ROADMAP.md` conceptual chain: fixed dish + PLL LNB + protected injection + DC-blocked IF SDR + host. | Specific hardware and protected supply/injection interface selection and bench reception evidence. A bought bias tee/SDR may satisfy it; no custom-board revision/package established. Do not invent a QO-100 PCB or TX order. |

## Solar interconnect: the viable ancillary candidate, with limits

`docs/fab/wing-order/ORDER-SHEET-solar-connector.md` specifies **34.60 × 20.00 mm**, 2 layers, **0.4 mm**, ENIG, unpanelized bare boards; three SS24/C50645 diodes hand-fitted. Suggested 10+ boards is a planning quantity, **not an order quantity proven paid**. Its opening “orderable” language is stronger than its own thin-board manual-review caveat: classify as **fabrication candidate pending manufacturer acceptance**, not unconditional approval.

The sheet mentions “four solar-cell tails,” but its parts/footprints and the per-cell circuit are **SC1–SC3 / D1–D3**. Do not turn that prose mismatch into a new cell count. `docs/fab/wing-order/interconnect/README.md` distinguishes the three **per-cell** diodes from the hub’s four **per-wing** D_BP diodes; the latter were included in the ordered hub and are not this separate PCB.

The board SHA matches the order sheet exactly:

```text
c05d5d5aa601b57c305574320fdeb8a98e1fcf8ada87b03cb0ed9998df1f0b0d
```

Existing package checked as a readable, CRC-valid ZIP (14 members):

```text
docs/fab/wing-order/interconnect-jlcpcb-upload.zip
9fae7ee39583d0bbbabab99c0479243ad9dcb4853c9f648e0b0f32748fab3e63
```

The recorded **40/40 byte-identical rebuild** is prior evidence from the order sheet, **not rerun here**. No generator was invoked. ZIP integrity is not a fresh source-to-Gerber/BOM/CPL parity proof. Older `ROUTING-STATUS.md` retains stale 44 × 20 mm and incomplete-sync prose; do not use that size over the hash-matched newer sheet. “34 tracks” in the first-article document corresponds to 32 segments plus 2 vias, not 34 segments.

Mandatory physical procedure exists at `docs/fab/wing-3d/FIRST-ARTICLE-TEST.md`; a procedure is not a completed test record. `JLC-QUESTIONS.md`, `VERIFICATION.md` and `PANELIZATION.md` retain assembly/panelization limitations. No panel is approved by this inventory.

## Carrier v9 is not solar interconnect v1

`docs/fab/wing-order/carrier/README.md` describes the long **184 × 25 mm** double-faced carrier with SC1–SC6 and legacy GND/RF_FEED provision lands. The newer wing tab decision ADR-134 removes those dead wing contacts and keeps only SOLAR_P/SOLAR_N. This is a different physical design from the small v1 connector.

Sources establishing retirement:

- `docs/adr/117-wing-airframe-foam-selection.md`, accepted operator decision: bought XPS/Depron, end-mount cells, do not build full-area FR4 carrier.
- `docs/adr/130-foam-wing-geometry-authority.md`: explicitly supersedes the FR4 spine/ribs carrier portion of ADR-049; authority/status distinction noted above.
- `docs/adr/132-wing-per-cell-bypass-interconnect-board.md` and ADR-134/135 establish the small electrical interconnect/schematic instead.

A live carrier export directory is therefore **historical manufacturing material**, not evidence it belongs in the next basket. Its ZIP is CRC-valid (23 members), SHA256 `b794bf56e38a63aff0b31503b0dd615e00c2b136e5e5a3a45219f578680cabf3`.

## Fresh native checks (read-only)

Executed on the explicit original PCB paths, retaining their adjacent project/library context:

```text
kicad-cli pcb drc --format json --severity-all --exit-code-violations \
  -o <scratch>/ancillary-<board-stem>.json <explicit-board-path>
```

No refill, board save, generation, export or source modification was performed. Reports were written outside the repo under the runtime scratch path `/home/c08r4d0r/.tmp/ancillary-*.json`. DRC did **not** request schematic parity; an empty parity field is not a parity PASS.

| Board | SHA256 | Native exit | Violations | Opens |
|---|---|---:|---:|---:|
| interconnect v1 | `c05d5d5aa601b57c305574320fdeb8a98e1fcf8ada87b03cb0ed9998df1f0b0d` | 0 | 0 | 0 |
| carrier v9 | `34f103774bfba921eacbac99a9a73dc0fd2f28a680cf6f665e9556ba55fcd2fa` | 5 | 37 warnings, 0 errors | 0 |
| auto-BOOTSEL routed | `212ce55ddcee09c24f61c5fbcd9ee9ae2e59f47277a27055613a94aac54de6a2` | 0 | 0 | 0 |
| auto-BOOTSEL placed | `d6f02655e8b3825e04f54cdd173dc85feaae98167a4072b67915ee8c4ab387d8` | 5 | 0 | 9 |

Carrier warnings: 15 library footprint issues, 9 silk-edge clearance, 6 nonmirrored back text, 2 silk overlap, 2 text height, 2 dangling tracks and 1 silk-over-copper. Exit 5 means findings, not checker failure. Source track counts were whitespace-independent text counts, not a connectivity proof; native DRC supplies the separate connectivity result.

## Ordered boundary and other named boards

The **v10 flight hub is already ordered**. Read `v10-order-placed-2026-11-10` annotation: the placed package is `docs/fab/v10-order-double-sided/v10-jlcpcb-upload.zip`, 10 boards, both-side Standard assembly, 23 placements (19 top / 4 bottom). This pass independently hashed the current ZIP to the annotation’s exact `e7d3ce548eaf7671d58ca0791cbfa89570a7eb58cb8143f8e86adaf821837044` and checked ZIP CRC. Preserve it; it does not prove a separate solar connector/carrier/interposer purchase. Tag evidence is repository-recorded purchase evidence, not a newly retrieved vendor invoice.

For completeness, other active named system-board functions belong in the parent inventory, **not hidden ancillary additions**:

- Next flight hub **v11** (separate from ordered v10).
- **Base-station radio modem / controller**, including regulator repair and the current small/F33 population architecture.
- **Power management / inflator / pre-stretch pressure-controller core and actuator interfaces**. These overlap in evolving design decisions; do not count every alternate `pressure-controller-core` placement/routing/coupon file as a separate production order. The current hardware roadmap specifically points to `routing/batch6.kicad_pcb`, so the November claim “no board on master” is obsolete.
- **PCB test coupons, legacy hub variants, `fg_in_filled.kicad_pcb`, `test_routed.kicad_pcb`, archived scratch boards and auto-BOOTSEL placed snapshot** are not independently established production purchases merely because PCB files exist.

The dated program manifest contains five historic functions (hub, wing, base station, pre-stretch, auto-BOOTSEL). The November four-board request names next flight, solar connector, base station, pre-stretch. The December hardware roadmap adds tracker/encoder integration and receive-first QO-100 equipment, **not an approved fixed count of new custom PCBs**. No additional named production PCB beyond these functions was established by this ancillary search.

## Source pointers

- `docs/fab/FOUR-BOARDS-ORDER-STATUS.md` (dated request/classification, several states now obsolete).
- `docs/plans/PROGRAM-BOARD-COMPLETION-PLAN.md` (dated complete program manifest; explicit snapshot warning).
- `docs/balloon/BALLOON-WORK-SURVEY.md` §A (historic “wing not ordered”).
- `docs/analysis/HARDWARE-DELIVERY-ROADMAP.md` (December pending hardware functions).
- `docs/roadmap-ground-station.md`, `docs/analysis/tracker-adoption.md`, ADR-160 (controller and required encoder boundary).
- `tracker/hardware/auto_bootsel/auto_bootsel_pcb.py` and its `tests/test_auto_bootsel_pcb.py` (legacy circuit/population intent; suite was inspected, not run).

**Conclusion:** carry **solar interconnect v1** forward as the distinct pending fabrication candidate; keep **auto-BOOTSEL** visible as a legacy optional scope decision; track **tracker/encoder hardware** as unresolved implementation/procurement rather than a fictitious release PCB. Remove **carrier v9** from the default new-order list as superseded, preserve **ordered hub v10**, and do not manufacture a custom QO-100 board requirement from a conceptual receive chain.
