# Balloon hardware delivery roadmap

User-authorised scope: base station, power management, pre-stretch controller and Yagi tracker. Planning baseline: 9ec58c38. This document does not certify any hardware.

## Completion contract

An implementation is not DONE until its exact reviewed head passes relevant tests and CI, is merged to the default branch, and the remote merge and post-merge checks are verified. Record commands, exit codes, evidence paths, PR and merge SHA. Regressions must first fail on the defective input. Wire enduring checks into CI and the actual staged-byte pre-commit path where relevant. Never bypass a failing gate.

Distinguish source tests, generated-artifact tests, simulation, bench verification and physical qualification. Tests that cannot yet run remain explicitly pending, with their missing equipment/input named. Never infer wind survival, thermal capacity, antenna performance or electrical safety from software tests.

Deliver source-labelled visuals to the originating Signal conversation in English at milestones and blockers, approximately every 15 minutes during active work at tool boundaries, and in final hardware progress reports. Use actual 3D renders when models resolve, annotated board views otherwise; label conceptual drawings and missing models. Do not present unchanged images as progress.

## Priority 1 — regulator repair (SOON)

Tracking reference supplied by operator: `t_2301ab69`. Card-system state must be verified separately; the reference is not evidence of completion.

Status: OPEN, fabrication blocked. PR #801 repairs the v2 mapping, pending review and merge. Legacy-only passing tests did not cover v2 or the board. Actual staged-index pre-commit enforcement remains missing.

- [ ] Reproduce failures against current source and emitted netlist using manufacturer pin functions, not a copied generator table.
- [ ] Review and merge the v2 source/netlist mapping repair in PR #801 (ADR-161);
      six-test RED/GREEN evidence is recorded in REGULATOR-V2-PINMAP-VERIFICATION.md.
      Implementation and local tests are not completion before merge.
- [ ] Correct v2 source; test fixed-output FB connection, enable bias and supply limits.
- [ ] Audit every affected board independently; net-name changes must not preserve old wrong-net copper.
- [ ] Add positive and single-fault negative controls, CI and actual hook integration.
- [ ] Independently review and merge; record post-merge checks.
- [ ] Qualify current/thermal capacity for permitted small/F33 population modes. Physical power-up remains pending until circuit is independently approved.

## Priority 2 — tracker adaptation (SOON; parallel source/software work)

Tracking reference supplied by operator: `t_8c4ce159`.

Status: OPEN. Reuse an existing design rather than inventing the mechanism. SatNOGS v3 is a candidate, not yet a qualified load-rated assembly.

- [ ] Pin mechanical/controller/firmware revisions and verify source files and licences.
- [ ] Reuse existing telemetry and tracker interfaces after inspecting their actual behaviour.
- [ ] **Implement output-shaft angle feedback on BOTH axes (ADR-160).** Magnetic absolute sensor on the output shaft after the gearbox, not on the motor shaft and not a step count. Sensor, magnet retention, supply, bus and connector belong in the electrical design; homing and limit switches stay independent. Pointing must be servoed against measured angle and must fault on sensor loss or persistent error.
- [ ] Implement dry-run pointing with coordinate validation, station configuration, stale-fix handling, angular wrap and zenith cases; test before enabling outputs.
- [ ] Verify protocol, bounded movement, timeouts, homing, limits, interruptible stop and cable management. RESET may trigger homing; do not treat it as harmless.
- [ ] Review ESP32 supervision of a subordinate ATmega controller as an explicit architecture exception; verify RS485/logic levels and independent motor-disable path.
- [ ] Create visual mounting concept and load budget from selected antenna geometry; no invented load ratings.
- [ ] Bench-test actual controller, then loaded mechanics and outdoor limits. Simulation cannot qualify unpowered holding or wind resistance.
- [ ] Review, merge, verify default-branch tests and attach evidence. Software completion does not close pending physical tests.

## Subsequent release dependencies

- Base station: ESP32-S3 schematic-to-board parity; every radio control net needs a real MCU endpoint; resolve VTCXO direction before connecting to a supply. Support small LoRa2021 and large F33 as alternatives, one per channel. Ground-station size/weight are not binding.
- Ethernet: ESP32-S3 has no native EMAC. Compare external MAC+PHY versus host USB; PHY-only designs and their cost claims are invalid. Slow radio does not forbid L2 bridging.
- Power/pre-stretch: inspect current artifacts (including pressure-controller-core/routing/batch6.kicad_pcb), not only older placement files. Add independently checked actuator power and hardware shutdown; preserve inhibited actuation until qualified. Related roadmap: ../prestretch/ROADMAP.md (from docs/, use docs/prestretch/ROADMAP.md).
- Combining boards: compare complete power, noise, protection and interface requirements; do not retain a size-only split argument after the operator relaxed size. Combining does not remove independent actuator protection.
- Release: native ERC/DRC, schematic/netlist/PCB parity, verified BOM/CPL and population choices, manufacturer capability checks, assembly evidence and reproducible release package. Purchase, upload and physical actuation require separate authorization.

## Execution cadence

Scheduled continuation was created as `d8efdb0f2869`, every four hours for twelve runs. Verify scheduler state before relying on it; this record is not proof of execution. Each run takes one bounded unblocked deliverable, checks for overlapping workers and existing PRs, and updates evidence rather than spawning duplicate implementations. Stop and report precise human blockers rather than inventing progress.
