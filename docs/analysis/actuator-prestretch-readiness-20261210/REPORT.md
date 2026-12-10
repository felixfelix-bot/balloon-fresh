# Pre-stretch required-actuator presence gate — 2026-12-10

**BLOCKED. No actuator circuit was added and no hardware was energized.** This change implements an executable, fail-closed *necessary presence* test, not a general readiness certification. The actual pressure-core netlist has **26 components and 0/7 required actuator roles**. Fresh native schematic export returns the same verdict as the committed netlist. The unchanged batch6 board is not a combined station implementation.

## Baseline and scope

Private worktree from fetched master, through `balloon-electrical-review`. At inspection:

```
git fetch origin --quiet                         # exit 0
branch: feat/actuator-prestretch-readiness-20261210
HEAD:          6c0cd7a46bba87160f02d925bb3eece2e29b1bff
origin/master: 6c0cd7a46bba87160f02d925bb3eece2e29b1bff
left/right: 0 0
python3 scripts/param_ssot_check.py               # exit 0
```

AGENTS and actuator reference read. No AGENTS, roadmap, generator, schematic, board, radio, regulator or diode changes. No purchasing/routing/physical testing. ESP32-S3 and no-carrier-RF architecture preserved; this does not promote the legacy pressure core to the ADR156 combined design.

## Selection audit — not inferred from placeholder footprints

- `docs/analysis/pump-selection.md:3–5,45–47,135–162`: preferred **JSG OD-05TVB-S.1**, dual-direction 12 V brushless pump, stated 4 W, is explicitly **consultant analysis, not a decision**. Boxer 5KS is an alternative. No startup/stall/inrush waveform or exact accepted electrical load is specified. **4 W / 12 V is not a startup rating**, and does not qualify switching the supply of a brushless controller by PWM.
- `docs/adr/152-valve-selected-by-envelope-class.md:43–49,95–102`: accepted **class** is small direct-acting **12 V DC normally closed**, contingent on envelope selection; **no exact valve selected**. The previously suggested SMC VQZ1121 is withdrawn as default. `fill-valve-selection.md:104–107,139–140` explicitly lacks exact suffix, coil current and fail-closed proof. Do not treat the analysis's 24 V listing as the accepted load.
- `docs/prestretch/RIG-ELECTRONICS-SPEC.md:204–239,247`: AO3400A, 100 ohm series resistor, 100k pulldown and SS24 are **provisions** around an old provisional 6 V / 500 mA load, not a qualified pump. Connector remains JST-XH versus screw terminal. Pre-stretch does **not** require an electrical fill/release valve, but does require independent passive relief. Thus this gate requires pump roles only; it does not invent a pre-stretch solenoid requirement from the combined inflator.
- `docs/adr/151-pump-rail-and-actuation-power.md`: 9–18 V, 2 A continuous and 5 A/10 ms are **rail design targets**, not selected-pump measurements. Independent pump branch protection is retained, whether separate or combined; no pump current through logic buck.
- `docs/adr/156-combined-board-one-esp32-s3.md:28–39,68–74`: one ESP32-S3-WROOM-1U in the combined board; hardware gating for overpressure, sensor fault and watchdog, no radio/USB actuation writer. Pre-stretch remains a separate qualification scope.
- `docs/adr/088-prestretch-differential-pressure-qualification.md:25–39,43–49`: qualified envelope limits are absent; passive relief plus independently verified pump-off path are mandatory. A weak pulldown cannot defeat command stuck HIGH or a shorted FET; pump-off cannot vent trapped pressure.

## Exact missing inputs (measured repository gaps, NOT invented electrical ratings)

| Required input | What is actually present | Missing evidence needed to freeze circuitry |
|---|---|---|
| Exact pump assembly/variant and accepted selection | Preferred model in non-decision analysis only | Accepted exact variant; primary wiring/interface and voltage tolerance; whether two-wire supply switching or separate PWM input is permitted |
| Load electrical envelope | Candidate 12 V / 4 W; legacy provisional 6 V / 500 mA; rail target 2 A / 5 A | Startup peak AND duration, restart behavior, stalled/blocked-port current, continuous worst-case current versus voltage/pressure/temp; duty and switch-off transient |
| Source/harness | Separate load input/common ground; combined VIN_GS envelope | Exact supply current limit/transient response, cable resistance/length/gauge, connector/polarity/contact rating and return path; max available fault current |
| Independent branch protection | Required, absent in generator and emitted core | Fuse/eFuse identity, trip/I²t and source coordination, connector/trace ampacity; independent shutdown rated for actual load/fault |
| Independent shutdown architecture | Functional requirements in ADR088/156, not selected circuit | Independent overpressure input, sensor-fault/watchdog mechanism, allowed response delay, latched re-arm behavior; cutoff that handles MCU HIGH and main-switch short, including partial-power/brownout |
| Passive relief and plumbing | Required; no verified relief capacity | Exact relief part/path, opening/peak pressure versus maximum pump flow, blocked-flow and stuck-drive proof; no reliance on leakage |
| Envelope and measurement qualification | ADR088 explicitly UNKNOWN | Exact envelope/lot, accepted ΔP ceiling/ramp/dwell and circumference endpoint; calibrated sensor pair/manometer evidence and runtime integration |
| Valve, **only if selected application needs it** | Combined inflator class 12 V direct-acting NC; none mandated for pre-stretch | Exact suffix, coil pull-in/hold/current transient, suppression/release time and physical fail-closed proof; do not graft one into this pump-only scope |

These are evidence dependencies, not requests to the operator to invent component ratings. Pump selection still depends on qualified flow/pressure/relief capacity. No bounded driver design can be qualified from the present inputs.

## Executable gate and controls

```
python3 -m unittest discover -s tests -p test_prestretch_actuator_presence.py -v
python3 -O -m unittest discover -s tests -p test_prestretch_actuator_presence.py -v
python3 scripts/check_prestretch_actuator_presence.py \
  tracker/hardware/pressure-controller-core/core.xml
python3 docs/analysis/actuator-prestretch-readiness-20261210/reproduce.py
```

Gate: **0 = presence only, never safe to arm; 1 = measured structural defect; 2 = cannot measure**. The actual core returns **1**. Missing/unparseable inputs return **2**, not a synthetic defect. Required contract roles: branch fuse, independent series cutoff contact, load connector, command switch, startup-off gate bias, gate resistor, load flyback diode with cathode at positive terminal. This is a conservative named interface for an eventual low-side implementation, **not an approved relay design or parts selection**. A different legitimate topology must explicitly revise the contract with independent tests; arbitrary part renaming is not design validation.

The synthetic good XML is embedded independently in the test (no gate-constant import); its relay coil is an ideal interface with **no claimed safety controller behind it**. Each of 17 required pins is independently poisoned; all seven roles are removed one at a time; wrong device, DNP, missing/malformed XML and duplicate net names are rejected. The good fixture only proves that the limited structural predicate can pass. It does not prove component values/ratings, mechanical relief, watchdog autonomy, MCU origin of commands, PCB continuity, transient behavior or firmware interlock.

Executed: **7 tests pass normal and -O**, `make test-unit` **94 passed**, SSOT **PASS**. `test-results.json` holds exact commands/stdout/stderr/status from fresh execution. An initial missing-gate RED failed before implementation; review found duplicate net-name ambiguity, reproduced as **0 != 2**, fixed and rerun. Read-only reviewer was same routed model tier, **not a verified cross-family electrical signoff**. No live hardware tests were run or needed for this tooling-only change.

## Evidence image

`actual-schematic-candidate.png` is a native KiCad SVG export of the actual unchanged source, then annotated **CANDIDATE / NOT QUALIFIED**. `core.svg` preserves zoomable detail; some source text overlaps (not repaired here). No conceptual actuator drawing is substituted for missing circuitry. SHA256s are in `source-hashes.json`; image caption abbreviates the schematic hash. Reproducer requires KiCad CLI, rsvg-convert and Pillow. No 3D view or model completeness claimed.

## DECISIONS

- **Implement the missing-function guard, not a guessed driver.** Selected-load evidence is insufficient; a preferred pump and rail envelope are not its inrush/switching contract. Revisit when exact load, protection and shutdown inputs exist.
- **Preserve separate pump protection even for a common supply.** The fixture requires a dedicated pump fuse before cutoff, not a shared logic fuse. This is structural only; its rating is intentionally unknown.
- **Keep green test results distinct from the blocked board.** No waiver, no automatic arm path and no broad ready/orderable flag. This independently executable check is not wired into flight-board hooks or claimed as fleet CI enforcement.
