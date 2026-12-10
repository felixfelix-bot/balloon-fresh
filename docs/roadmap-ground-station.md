# Ground-station bounded continuation roadmap

2026-12-10 snapshot; task state is owned by manager, not this document.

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
