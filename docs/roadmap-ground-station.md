# Ground-station bounded continuation roadmap

2026-12-10 continuation snapshot; field-serviceability section updated 2026-12-25.
Task state is owned by manager, not this document.

## SOON: ground-station field-serviceability

Operator-approved scope: independently cold-swappable radios AND S3 controller,
retained/keyed connectors, accessible programming and strain relief. Flight stays
solder-down. [Interface draft](base-station/FIELD-SERVICEABILITY-INTERFACE.md) and
[ADR draft](base-station/FIELD-SERVICEABILITY-ADR-DRAFT.md) define this first bounded
milestone; hardware is NOT converted or qualified.

| Gate | State | Required evidence to close |
|---|---|---|
| FS0 — bounded documentation | Draft delivered | Source-grounded interface, ADR draft, review findings and report; no hardware completion claim |
| FS1 — mating-part selection | **PARTIAL**; still blocks placement/routing | Candidate pair evidenced with exact order codes, drawings and ratings: Harwin Datamate J-Tek `M80-5101642` (carrier male, internal-thread jackscrews) ↔ `M80-4001642` (daughterboard female, captive hex jackscrews); 7.30 mm mated height, 500 cycles, 3.0 A/contact all-loaded @25 °C, 2.2 A @85 °C, jackscrew-conditioned vibration/shock. Still OPEN: mated-height tolerance/3-D stack, radio-A-vs-B keying (family offers none — position count differs, which is *not* proven mis-mate rejection), price/lead time, and every bench item below. See [connector evidence](analysis/field-serviceability/CONNECTOR-SELECTION.md) |
| FS2 — electrical/carrier design | PENDING; USB path **OPEN** | Datasheet-verified unique-terminal map, revised schematic and generator/netlist parity, ERC, power/contact budget and decoupling ownership; SPI/USB integrity, supply drop/transients, grounding and no back-power test plan and evidence. USB interconnect decision (J-Tek mezzanine vs dedicated USB-C/service connector vs no S3 mezzanine) is evidence-only and fail-closed: see [USB interconnect decision](analysis/field-serviceability/USB-INTERCONNECT-DECISION.md) — S3 is Full-Speed-only; HT019 is off-band (≥50 MHz) and on the L-Tek part, so it cannot qualify or disqualify the FS link |
| FS3 — placement review | BLOCKED by FS1/FS2 | Actual mating geometry, service/tool access, cable/antenna clearances, retention loads and return paths; spatial review plus route trial |
| FS4 — routing | BLOCKED by FS1/FS2/FS3 | Routed carrier/daughterboards, stackup-based USB/SPI review, DRC and connectivity parity, no RF on our laminate. USB channel choice must be resolved by FS2 first |
| FS5 — mechanical verification | PENDING | Mated CAD and physical fit, measured stack height/mass, keying/mis-mate rejection, independent retention, cable strain relief and programming access |
| FS6 — electrical/RF bench | PENDING | Measured rails/drop/transients, source-isolation/back-power tests with USB, external power and powered interfaces individually/in permitted combinations; discharge verified before cold swap, USB enumeration/traffic and simultaneous SPI; baseline vs swapped-module packet performance and antenna/cable integrity, desense and emissions checks |
| FS7 — field cold-swap acceptance | PENDING | Repeat swaps of each radio and S3 with logged serials/firmware, identity/config restore, wrong/missing-unit safe behavior, approved cycle/load/performance limits met; reviewer sign-off |

FS1 evidence fields are blocking, not generic estimates. Connector selection is a
documented candidate, not a closed gate: **no placement or routing may start before
the remaining FS1 fields (mated-height tolerance, radio-A/B differentiation, load and
USB evidence) are closed**. See [connector evidence](analysis/field-serviceability/CONNECTOR-SELECTION.md).
Set numeric test limits before bench execution. No hotplug, purchase, flight-hardware
edit or fabrication release is authorized. Module-native coax is not an RF waiver.
See [milestone report](analysis/field-serviceability/MILESTONE.md).

## Existing continuation work (unchanged)

1. **SOON: tracker integration `balloon/t_8c4ce159`** — blocked pending the
   [source-pass milestone](analysis/tracker-adoption.md) and manager handoff.
   Reconcile existing tracker cards `t_56094102`, `t_3754cf63`, `t_a36b8060`
   before dispatch; do not duplicate or restart completed work.
   First implementation: tested absolute-angle Easycomm serial backend at
   `tracker/ground-station/antenna-tracker/ts/src/server.ts`, preserving legacy
   relative-step semantics. Then telemetry-to-AZ/EL, homing/limits/staleness,
   controller configuration and physical bench integration in bounded increments.
2. **Regulator recovery `balloon/t_2301ab69`** — blocked; first reproduce the
   reported regulator failure freshly on the actual revision/environment.
   Record failing command, input and measured failure before selecting a fix;
   no regulator diagnosis is established by the tracker source pass.
3. **Per implementation milestone:** applicable failing RED test, GREEN suite,
   coverage for changed behavior and fault paths, independent review, CI,
   pushed branch, merge to master only after gates, and master SHA/content
   readback. A PR alone is not DONE. Child opens source-pass PR; manager owns
   review/merge and task transitions.
4. **Regular visual progress:** attach actual renders at each mechanical change
   with CAD/source revision and SHA256 hashes, view labels and dimensions only
   when derived from source. This milestone supplies a conceptual PNG/SVG, not
   a manufactured or 3D-validated design. Next mechanical checkpoint opens and
   renders the pinned upstream assembly before changing antenna mounts.
5. **Physical acceptance remains pending:** explicit ADR-077 exception or compliant
   redesign; load characterization, brake/power-loss hold, wind/stow, weather,
   homing, repeatability, limits and cable-wrap bench evidence. Simulation and
   protocol tests cannot close these gates. No actuation, printing or procurement
   is authorized by this roadmap.
6. **REQUIRED, not optional: output-axis encoders (operator decision 2026-12-10).**
   One absolute encoder per axis on the **output shaft**, so backlash and motor slip
   are measured rather than assumed. Homing switches remain limits/reference only.
   Applies to all three layers, and each is a deliverable:
   - **Mechanical:** encoder mount, diametrically-magnetised magnet carrier, air-gap
     tolerance and cable routing in the tracker CAD.
   - **Electrical:** per-axis sensor connectors plus the address-collision fix — two
     same-address I²C sensors need separate buses, a mux, or selectable-address parts.
   - **Firmware/test:** closed loop compares measured vs commanded angle; RED/GREEN
     tests for encoder dropout, stale sample, axis disagreement and unreachable target.
   The host must never present a commanded angle as a measured one. Encoders still do
   not prove wind holding or power-loss hold — those stay with item 5.
