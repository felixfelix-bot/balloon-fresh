# Balloon ground-station tracker: reuse-first adaptation

STATUS: PROPOSED ADAPTATION, not an accepted safety exception or qualified build.
Source pass: 2026-12-10; local baseline `9ec58c38` (PR #796).

## Recommendation

Build on **SatNOGS v3 mechanics and its Easycomm controller boundary**, not a new
positioner. It has editable assembly/part sources, a BOM, build documentation and
an existing controller implementation. This milestone selects the adaptation basis,
not load capacity or a purchased BOM. No hardware was printed, actuated or ordered.

| Candidate | Evidence and disposition |
|---|---|
| SatNOGS v3 | [Official wiki](https://wiki.satnogs.org/SatNOGS_Rotator_v3): Beta; torque `?, ~30 Nm`, brake `?`. Most complete reuse basis, **not a 30 Nm rating**. |
| Tysonpower NEMA23 | Reported inability to handle a 1.2 m dish is a warning, not a Yagi test. The supplied blog route failed retrieval in this pass; do not promote that report into verified capacity or reject solely on motor size. Not selected over the directly inspectable SatNOGS source. |
| OpenHD | [Source README](https://github.com/kolins-cz/antenna-tracker-mechanics): tripod/electronics unfinished, firmware future work, RAMPS/Marlin test only. USB and tilt-motor power through slipring, **not RF**. More integration work than SatNOGS. GPL v2.0 stated in README. |

## Exact upstream reuse boundary

Mechanics repository: https://gitlab.com/librespacefoundation/satnogs/satnogs-rotator
at **`2dac353432dc3a6f0ce0947b355917565cf5bd71`**, inspected checkout,
**CERN OHL v1.2** (`LICENSE`). This is an inspected development snapshot, not a
claim that it equals a qualified release. README warns master can break.
Pinned [tree](https://gitlab.com/librespacefoundation/satnogs/satnogs-rotator/-/tree/2dac353432dc3a6f0ce0947b355917565cf5bd71).
Reuse `assemblies/A1050-1_az_el_rotator.fcstd`, frame/axis assemblies,
`rotator-bom.ods`, `part-number-list.ods`, homing/endstop/encoder mount geometry
(`C1041-1`, `C1042-1`, `C1043-1`) and enclosure interfaces. Modify the antenna
attachment and balance for measured Yagi loads; do not redraw a guessed rotator.
CAD sources were inventoried, not dimensionally or structurally validated.
Retain attribution and CERN OHL notices and publish modified design sources under
its terms when distributing; this PR contains an original conceptual diagram,
not copied CAD or manufacturing files.

Controller firmware: https://gitlab.com/librespacefoundation/satnogs/satnogs-rotator-firmware
at **`59882109b4c524b3a9297633b7170487ced62e29`**. `LICENSE` is **AGPL v3**,
but `libraries/easycomm.h` says GPLv3: preserve notices and resolve per-file scope
before copying firmware. Prefer an external-controller protocol seam first.
Inspected `libraries/easycomm.h`: 19200 baud RS485, absolute degrees,
combined `AZ123.4 EL45.6` plus newline; `AZ EL` queries position.
Reuse upstream `stepper_motor_controller/stepper_motor_controller.ino` and
`libraries/{easycomm,endstop,motor,watchdog}.h` as the controller basis after
hardware/configuration verification, not by flashing the current ESP32 board.
Protocol acknowledgement, stop semantics and fragmented-input robustness need tests.

## Operator decision: output-axis encoders are REQUIRED, not optional

**2026-12-10, operator (Felix):** *"Write the Axis encoders what we need… make sure that
it's included in the thing we design and Included in what we build."*

So absolute axis feedback is a **design requirement for our tracker**, not an upgrade:

- **Two encoders, one per axis** (azimuth and elevation), reading the **output shaft** so
  gearbox backlash and any motor slip appear in the measurement.
- **Absolute sensing** — position is known at power-up without a homing move. Homing switches
  stay as a reference/limit function, not the only position source.
- **Feedback loop closes between encoder and motor** inside the tracker controller. The
  ESP32 sends target angles; it does not drive steps.
- The host must distinguish **commanded** angle, **measured** angle and **stale/unknown**
  state. Never report commanded position as if it were measured.

### Candidate part, and the trap that decides the wiring

The pinned upstream firmware (`59882109`) carries an **AS5601** magnetic rotary driver. That
is evidence the part class fits that controller, **not** evidence the selected revision is
fitted with it, nor that both axes are wired to it.

If we use AS5601/AS5600-class sensors, the fixed I²C address is the real constraint:

```
two sensors, same address  ->  one bus cannot host both
option A: separate I²C bus per axis
option B: I²C multiplexer on one bus
option C: a sensor family with selectable address
```

Also required: a **diametrically magnetised magnet** on the shaft end, correct air gap,
off-axis tolerance, and the magnet mechanically secured so it cannot shift under wind
vibration. A loose magnet reads a plausible wrong angle, which is worse than no encoder.

These are verification items — the datasheet tolerance figures are not yet checked in-repo.

### What this changes

- **Mechanical:** encoder mounts, magnet carriers and cable routing become part of the
  tracker CAD; they are no longer a later addition.
- **Electrical:** axis sensor connectors and any mux/bus split belong on the tracker
  controller interface, not only on a bench harness.
- **Firmware/test:** the closed-loop path needs tests for the cases that matter — encoder
  disagreement, encoder dropout, stale sample, and a target unreachable by commanded motion.
- **Still unqualified:** wind rating, power-loss hold and backlash figures remain open
  physical gates. An encoder proves *where the axis is*; it does not prove the drive can
  hold it.



## Existing code: actual integration seams

Under `tracker/ground-station/antenna-tracker/`:
- `ts/src/server.ts`: real serial transport, relative `AZ <steps>` / `EL <steps>`
  and `AZ done` / `EL done` waits. Reuse its host tooling, introduce a separate
  absolute-angle Easycomm backend; never reinterpret degrees as relative steps.
- `antenna_tracker_usb.ino`: four-wire 28BYJ-48 stepping and blocking moves;
  STOP explicitly not implemented. Not a NEMA17/NEMA23 driver backend.
- `antenna-firmware/src/main.rs`: likewise four-wire, blocking relative steps.
- `mcp-antenna/src/main.rs`: move tool only updates an in-memory position counter;
  not evidence of physical movement or an encoder reading.

No tiny configuration adapter can safely bridge this units/protocol/driver gap.
No code stub is added. Next bounded implementation: extract serial backend from
`ts/src/server.ts`, add an explicit Easycomm absolute-degree interface and fixture
transport tests (RED then GREEN) for framing, query parsing, timeouts, stale
telemetry and rejection before homing; retain the legacy step backend explicitly.
Hardware stop/feedback validation remains a separate mandatory bench gate.

## Necessary changes and unresolved choices

Preserve ADR-071's Yagi-first baseline: one shared boresighted AZ/EL assembly,
no extra PA or dish initially. Exact antenna count, models, bands' mechanical
arrangement and polarization remain unselected; a three-Yagi Mercedes/star is
only a proposal. Measure mass, centre of gravity, wind area/lever arm and pointing
budget before choosing shaft/bearings, motors, gear ratios, brake and mounting.
Size/weight are not operator constraints, but loading and safe handling are.
Small LoRa2021/F33 population is separate scope: no footprints or radio changes.

**ADR-077 conflict:** upstream printed gearing/load-path parts are NOT approved
by existing metal-load-path, purchased-reducer and independent-hold invariants.
Seek an explicit operator-authorized **supervised prototype exception** before
physical reuse: guarded low-energy bench, no elevated antenna/public access,
restrained load, emergency cutoff, no unattended/outdoor use. Set numerical
load/speed limits from the bench fixture before motion, not invented here.
Without that exception, adapt upstream mounting to purchased reducers/metal load
path and independently qualified holding hardware; this is a larger CAD change.
A worm is not inherently fail-safe. Do not silently rewrite ADR-077.

Balloon telemetry plus verified ground coordinates produces AZ/EL (not TLE
satellite predictions). Add timestamp/age validation, coordinate/datum checks,
calibrated boresight, homing/reference sensing, travel limits, wrap avoidance,
feedback plausibility and bounded command rate. Stale position must inhibit new
tracking; a validated park sequence is permitted only with valid position/limits.
Power failure requires independent mechanical restraint, not a software park.
Weather, wind stow, water ingress and cable fatigue need physical qualification.
Keep radio near antennas with short coax; longer Ethernet + power to host.
ADR-159's ESP32-S3 needs external MAC+PHY, not bare RMII PHY. No Ethernet part is
selected. Do not route RF through an unqualified electrical slipring.

## Visual and acceptance status

![Conceptual reuse boundaries](figures/tracker-adoption.png)

Concept only: green = upstream reuse candidate; blue = project adaptation;
amber = unverified/authorization gates. Arrows are logical interfaces, not wiring.
SVG is editable; PNG is an actual raster render, **not a CAD/3D render**.
No dimensions, wind rating or fabricated bench result are shown.
See [continuation roadmap](../roadmap-ground-station.md). Bench wind/holding,
firmware builds, hardware movement and end-to-end tracking remain unverified.
