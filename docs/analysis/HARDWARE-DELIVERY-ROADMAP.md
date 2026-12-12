# Balloon hardware delivery roadmap

User-authorised scope: base station, power management, pre-stretch controller, Yagi tracker and the planned QO-100 receive-only stepping stone below. Original planning baseline: 9ec58c38; QO-100 addition baseline: 10ad99f8. This document does not certify any hardware.

## Completion contract

An implementation is not DONE until its exact reviewed head passes relevant tests and CI, is merged to the default branch, and the remote merge and post-merge checks are verified. Record commands, exit codes, evidence paths, PR and merge SHA. Regressions must first fail on the defective input. Wire enduring checks into CI and the actual staged-byte pre-commit path where relevant. Never bypass a failing gate.

Distinguish source tests, generated-artifact tests, simulation, bench verification and physical qualification. Tests that cannot yet run remain explicitly pending, with their missing equipment/input named. Never infer wind survival, thermal capacity, antenna performance or electrical safety from software tests.

Deliver source-labelled visuals to the originating Signal conversation in English at milestones and blockers, approximately every 15 minutes during active work at tool boundaries, and in final hardware progress reports. Use actual 3D renders when models resolve, annotated board views otherwise; label conceptual drawings and missing models. Do not present unchanged images as progress.

## Priority 1 — regulator repair (SOON)

Tracking reference supplied by operator: `t_2301ab69`. Card-system state must be verified separately; the reference is not evidence of completion.

Status: OPEN, fabrication blocked. PR #801 repaired the v2 **source and netlist** mapping and is now merged on the default branch (ADR-161). **The boards were never corrected:** on 2026-12-11 three boards of record were measured with `pcbnew` and still carry the pre-correction `U_REG` pad map — the 9–18 V input on PGND, ground on VIN. See `docs/analysis/regulator-pad-map-audit.md`. A board-level gate (`tracker/hardware/regulator_pad_map.py`, blocking CI step, staged-index pre-commit hook) now enforces the datasheet map and fails closed; it is ledgered for exactly those three boards and cannot be widened.

- [x] Reproduce failures against current source and emitted netlist using manufacturer pin functions, not a copied generator table (`REGULATOR-V2-PINMAP-VERIFICATION.md`).
- [x] Review and merge the v2 source/netlist mapping repair (ADR-161, merged).
- [x] Correct v2 source; test fixed-output FB connection, enable bias and supply limits.
- [ ] Audit every affected board independently; net-name changes must not preserve old wrong-net copper.
      **Measured per board, not yet repaired** — see `docs/analysis/regulator-pad-map-audit.md`:
      `base_station_routed_final` and `base_station_dual_lr2021_62x50` wrong on pads 1,2,3,5,6,7;
      `tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb` wrong on 1–7 and still
      valued TPS62162 (3.3 V) with the 100k/22.6k divider fitted. All three NOT order-ready.
- [x] Add positive and single-fault negative controls, CI and actual hook integration (board-level
      `regulator_pad_map.py` + 18 controls + blocking CI step + `.githooks/pre-commit` staged-index gate).
- [ ] **Repair the three boards** (board change, not a check): reassigning pads invalidates surrounding
      copper on the routed boards, and pad 4 → GND is blocked by `REG_SW` between two same-net pads at
      0.5 mm pitch, which points at a land-pattern change. Base station needs schematic-first
      regeneration (ADR-114). Each repair must delete its ledger entry in the same commit.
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

## Early stepping stone — QO-100 receive-only station (PLANNED)

User-authorised roadmap addition, 2026-12-10; source baseline `10ad99f8`.
Build receive experience before balloon operation, without displacing the regulator
repair. **Not implemented or qualified; no purchase, transmission or airborne
uplink is authorised.** This is scoped planned work, not an accepted hardware ADR
or a replacement for the balloon gateway architecture.

Conceptual interface diagram — proposal, not built hardware. `[S1]` is the AMSAT-DL
NB frequency/operating source below; `[S2]` is the BATC remote receiver; `[P]` marks
project-proposed interfaces whose selected hardware still needs verification.

```text
QO-100 NB downlink [S1] (~10.4895 GHz at lower beacon)
  -> independent fixed dish + QO-100-compatible PLL LNB [P]
  -> IF coax carrying LNB DC in the opposite direction [P]
  -> protected DC injector / bias tee [P] <- suitable protected LNB supply [P]
  -> DC-blocked IF output [P] -> IF-capable SDR receiver [P] -> USB -> host [P]

BATC WebSDR [S2] -> Internet -> host browser (remote RX alternative only)
Balloon antenna/tracker [existing scope] -> separate pointing path
```

A typical **9.75 GHz LNB LO** gives `10,489.5 - 9,750 = 739.5 MHz` IF at the
lower beacon; this is arithmetic using an assumed LO, not a selected-part claim.
Verify actual LO, IF tuning coverage, stability, polarisation/band selection,
supply voltage/current, connector compatibility and SDR maximum input level
against specific hardware later. A 10 GHz SDR is **not** required after the LNB.
Do not assume a USB SDR's built-in bias tee can power the LNB: verify the protected
injection path and DC isolation at the SDR before connection.

- [ ] Select and document dish/site visibility, PLL LNB, protected injection and
  IF SDR-to-host interfaces; seek separate purchase approval if needed.
- [ ] Measure receive stability (warm-up and temperature drift, frequency error,
  SNR, dropouts and USB capture continuity) and decode an identified QO-100 beacon.
  Record equipment/revisions, settings, duration, logs and actual decode results;
  define acceptance thresholds before testing. These tests are **not run**.
- [ ] For simultaneous balloon tracking and QO-100 reception, retain an independent
  fixed dish: do not promise both targets from one moving antenna. Check actual
  site coverage and obstructions; neither satellite service nor local reception
  has guaranteed availability.
- [ ] Use BATC WebSDR for an early remote-receive comparison if available. It is
  Internet-dependent and cannot prove the local dish/LNB/SDR chain works.

### Later investigation — bidirectional discovery/rendezvous, not TX approval

Record the user's interest in low-rate bidirectional discovery. A small rendezvous
exchange is technically plausible; do **not** reject it merely for low bitrate or
because the satellite is a relay rather than a peer. That does not make the
proposed traffic permissible, or establish FIPS transport compatibility.

- [ ] Check the actual message/traffic model against current operator rules and
  jurisdiction-specific licensing, airborne operation, automation and traffic
  approvals **before any transmission**. [S1] explicitly prohibits gateway traffic
  and relaying outside its disaster-communication exceptions; those exceptions
  require the applicable operator/regulatory permissions and are not assumed here.
- [ ] Treat compatibility of FIPS encrypted transport with amateur-service rules
  as a **separate unresolved blocker**, not something solved by reducing bitrate.
  Do not describe this as an approved Internet gateway or encrypted FIPS bearer.
- [ ] If a lawful, operator-permitted experiment is established later, specify a
  compliant NB waveform and station design: [S1] limits conventional NB signals
  to **2.7 kHz maximum bandwidth** and requires **full-duplex monitoring of one's
  own downlink while transmitting**. Standard balloon LoRa/FLRC waveforms are not
  eligible NB waveforms. A receive-only demonstrator closes none of these TX gates.

Sources checked 2026-12-10 (re-check before design or operation):

- **[S1] Primary operator guidance:** [AMSAT-DL P4-A NB transponder bandplan and operating guidelines](https://amsat-dl.org/en/p4-a-nb-transponder-bandplan-and-operating-guidelines/).
- **[S2] Remote receiver:** [BATC / AMSAT-UK QO-100 NB WebSDR](https://eshail.batc.org.uk/nb/).
- Reproduce source retrieval with `curl -fLsS <source-URL>`; availability of the
  page proves neither reception nor permission for a proposed traffic model.

## Subsequent release dependencies

- Base station: ESP32-S3 schematic-to-board parity; every radio control net needs a real MCU endpoint; resolve VTCXO direction before connecting to a supply. Support small LoRa2021 and large F33 as alternatives, one per channel. Ground-station size/weight are not binding.
  - **Enforced since 2026-12-12** (PR #820, merge `2865724b`, post-merge `Tests` + `Host Unit Tests` green). `control_endpoint_gaps()` in `tracker/hardware/netlist_pad_map.py` fails a control-class net carrying exactly one node. Measured on that merge: v11 `U_C` (ADR-119 Site C) has four — `/U_C_CS_N`, `/U_C_BUSY`, `/U_C_RESET_N`, `/U_C_IRQ` — so **v11 now fails the gate at 15 defects and is not releasable until Site C is wired**. Base-station v2 passes (both radios wired to `U_MCU`). The rule is deliberately narrow: a control net with two or more non-MCU nodes is not flagged, because series-element wiring is ordinary; the residue (a control net ending at a bare pull-up) is uncaught. Where no known MCU ref is present it reports a NOTE — un-run, never green.
  - Still open, and not addressed by #820: **wire Site C**, and confirm ESP32-S3 schematic-to-board parity.
- Ethernet: ESP32-S3 has no native EMAC. Compare external MAC+PHY versus host USB; PHY-only designs and their cost claims are invalid. Slow radio does not forbid L2 bridging.
- Power/pre-stretch: inspect current artifacts (including pressure-controller-core/routing/batch6.kicad_pcb), not only older placement files. Add independently checked actuator power and hardware shutdown; preserve inhibited actuation until qualified. Related roadmap: ../prestretch/ROADMAP.md (from docs/, use docs/prestretch/ROADMAP.md).
- Combining boards: compare complete power, noise, protection and interface requirements; do not retain a size-only split argument after the operator relaxed size. Combining does not remove independent actuator protection.
- Release: native ERC/DRC, schematic/netlist/PCB parity, verified BOM/CPL and population choices, manufacturer capability checks, assembly evidence and reproducible release package. Purchase, upload and physical actuation require separate authorization.

## Execution cadence

Scheduled continuation was created as `d8efdb0f2869`, every four hours for twelve runs. Verify scheduler state before relying on it; this record is not proof of execution. Each run takes one bounded unblocked deliverable, checks for overlapping workers and existing PRs, and updates evidence rather than spawning duplicate implementations. Stop and report precise human blockers rather than inventing progress.
