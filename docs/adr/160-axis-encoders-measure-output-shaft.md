# ADR-160 — Azimuth and elevation are measured at the output axis, not inferred from motor steps

- **Status:** accepted (operator instruction, 2026-12-10)
- **Date:** 2026-12-10
- **Operator instruction (verbatim):** *"Write the Axis encoders what we need. Thanks for clarifying. Please make sure that it's included in the thing we design and Included in what we build"*
- **Supersedes:** the step-count-only position estimate used by the stock SatNOGS stepper configuration
- **Relates:** ADR-077 (bought, self-locking gearing), ADR-081 (ground-station tier ladder), ADR-159 (base station is a radio modem)

---

## 1. The decision

**Both tracker axes carry an output-shaft angle sensor. The commanded pointing angle is servoed against a measured shaft angle, not against a motor step count.**

The tracker must be able to state where the antenna actually points, and must be able to detect that it is not where it was told to be.

## 2. Why step counting is not sufficient

The upstream stepper firmware derives both reported angles from `AccelStepper.currentPosition()`:

```
control_az.input = step2deg(stepper_az.currentPosition());
control_el.input = step2deg(stepper_el.currentPosition());
```

That is the position the controller *commanded*, on the assumption that every pulse produced exactly one step and that nothing downstream slipped. It cannot detect:

- a missed or extra step under acceleration, load or driver fault;
- a slipping or stripped coupling, or a stripped printed gear;
- backlash, which makes the same step index correspond to different mechanical angles depending on approach direction;
- a wind-loaded antenna being pushed off target while the motor holds;
- a cable or obstruction limiting travel before the commanded angle is reached.

Every one of those failures is silent in a step-count system: the controller reports the commanded angle and is wrong. For an unattended station that is tracking a balloon that will not wait, a wrong-but-confident pointing angle is worse than an unknown one.

## 3. What is specified

| Item | Decision |
|---|---|
| Sensor type | Magnetic rotary position sensor, contactless, absolute within one turn |
| Part family | AS5601 (12-bit absolute over I²C, plus configurable A/B quadrature) — same family the upstream DC-motor variant already includes |
| Placement | On the **output** shaft of each axis, after the gearbox — not on the motor shaft |
| Interface | I²C for absolute reading and zero-programming; A/B available for the controller's own counting |
| Axes | Two, independently: azimuth and elevation |
| Magnet | Diametral magnet on the output shaft, with the sensor mounted at the datasheet air gap; mechanical retention of the magnet is a design requirement, not an assembly note |

**Why the output shaft:** a sensor on the motor shaft measures the motor, so it is blind to exactly the failure modes in §2 — gearbox backlash, coupling slip and gear damage. The whole point of adding the sensor is to observe the thing that moves the antenna.

## 4. Absolute-within-one-turn, and the elevation axis

The sensor is absolute within a single revolution. That is sufficient for elevation, whose useful travel is well under 360°, provided the zero position is mechanically established and the sensor is programmed at build time.

Azimuth may need to rotate through a cable-managed arc greater than 360° if continuous rotation is ever enabled. If that happens, absolute-within-one-turn is no longer self-sufficient and a revolution counter plus the home switch is required. **The first build is specified with limited azimuth travel and a managed cable loop**, so the single-turn absolute reading plus the home switch is sufficient. Continuous rotation is not approved by this record.

## 5. What this does not replace

The sensor complements the home/limit switches; it does not replace them.

- **Homing** still establishes the mechanical reference and the sensor zero.
- **Limit switches** still bound travel independently of any computed angle. A sensor that is unplugged, magnetically disturbed or reporting a stuck value must not be able to drive the mechanism into a hard stop.
- **A physical motor-disable path** remains required and independent of both the ESP32-S3 and the controller firmware.

A sensor that agrees with the controller is not a safety device. Two independent bounds — measured angle and physical switch — plus a power-side disable are the requirement.

## 6. Consequences

**Design:**
- Two sensor positions, two magnets, two I²C connections (or a shared bus with distinct addresses) must appear in the tracker electrical design, not only in a note.
- The sensor needs a defined supply, pull-ups sized for the bus rate and capacitance, and a connector or harness that survives outdoor service.
- The magnet must be retained against vibration and thermal cycling at the output shaft, where it also has to coexist with the bearing and the antenna mount.

**Firmware:**
- A pointing loop that compares measured to commanded angle, with a defined error threshold and a defined response when the threshold is exceeded.
- A startup state that refuses to move until the sensor has been read successfully and the axis has been homed.
- A fault state that disables motor output on sensor loss, implausible jumps or a persistent tracking error.

**Verification (all pending until run):**
- Sensor reads the true output angle, checked against a reference angle over the full travel of each axis.
- Deliberate fault injection: disconnect the sensor, hold the magnet away, jam the axis and confirm motion stops and the fault is reported.
- Backlash measurement in both approach directions.
- Agreement between commanded, measured and visual pointing angle under load.

None of this is satisfied by a passing host test. It requires the assembled mechanism on a bench.

## 7. Open items

- Exact sensor part and package are **not** finalised by this record; the requirement is the function and placement, and the AS5601 family is the working candidate.
- The I²C address plan depends on whether both sensors share a bus.
- The elevation zero and the azimuth home offset must be recorded per unit at build time.
- Whether the A/B output is used instead of I²C polling is a firmware decision, not an architecture decision.

## 8. Honest limitation

This record commits the design to measured axis feedback. It does **not** claim that any board, harness or firmware implementing it exists yet, and it does not close any fabrication gate. The measurement is a requirement on the built tracker; the tracker remains unbuilt until the mechanism, sensors and controller are together on a bench and the tests in §6 have been executed and recorded.
