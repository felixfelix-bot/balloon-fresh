> **STATUS: CONSULTANT ANALYSIS — NOT A DECISION RECORD.** No board/BOM/schematic changes, fabrication permission, or actuation qualification. Candidate for bench evaluation only.

# V11 SN74LVC1G123 timing candidate and incomplete worst-case budget

| Provenance | Value |
|---|---|
| Date / branch | 2026-12-16 / `pr/v11-cut-timing-analysis` |
| Worktree / base | `/home/c08r4d0r/worktrees/balloon-cut-timing` / `51122419095c4fc6597f81ff6079fecbaa23a33a` |
| Author / lens | Hermes delegated analysis; RC timing, not a thermal model or safety redesign |
| Read first | `docs/adr/051-hub-array-and-cut-topology.md`; `docs/fab/V11-CUT-CHANNELS.md`; `tracker/hardware/v11_cut_channels.json` |
| Reproduction | `python3 docs/analysis/cut_timing_model.py`; `python3 -m unittest discover -s docs/analysis -p test_cut_timing_model.py` |
| Exclusions | No GPIO/decoder changes, part replacement, generator edits, PCB edits, or bench actuation |

## 0. Answer first

1. **D1 — propose 100 kΩ (E24), 2.2 µF (E12) for a bench candidate**, not as production values. The large-C approximation `tW = K R C`, with **estimated K = 1**, yields **220.000 ms**. Do not import the approximately 0.45 coefficient of other monostables. This device's own 10 kΩ / 0.1 µF example gives 1 ms, hence K≈1.
2. **D2 — the part is plausible for this time scale, but not specified to guarantee ≥220 ms.** The 2.2 µF candidate extends past the 1 µF horizontal end of TI's plotted typical curves; no table provides min/max timing for this pair. It is an extrapolated bench candidate, not an interpolation-backed guaranteed design.
3. **D3 — no honest complete numerical worst-case interval exists yet.** With K fixed to 1 and no bias, ageing or leakage, the passive-only corner calculation gives **164.95083–283.89383 ms**. Even that incomplete interval misses a 220 ms minimum. A nominal match is not a minimum-width design.
4. **D4 — retain the safety blocker.** Valid repeated edges retrigger this device up to **100% duty** (TI p1); no finite aggregate on-time bound follows from R/C. Held-high-after-one-edge is the narrower mitigated fault. No thermal qualification or arbitrary-firmware safety claim follows.

These are analysis choices, not delegated authority to change the design. No independent consultant review or physical measurement was performed in this task.

## 1. Primary evidence and suitability check

**[TI]** [SN74LVC1G123, SCES586E, revised March 2024](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf), fetched 2026-12-16. PDF SHA256: `7248ef0ff62af4d2da172bb2900f0f1f136a6ae90109a6485228e01269fa1c1d`. Page numbers below are printed datasheet pages. Direct PDF text, rather than automatically reconstructed graph tables, was used: the cached web extraction's numeric graph tables are not reliable measurements.

| CITED location | What it establishes / does not establish |
|---|---|
| p1 description; p3 pin table | C connects **between pins 6 and 7**, R between pin 7 and VCC, not a generic capacitor-to-ground RC. Pin 7 is the positive side if polarized. |
| pp4–5 §5.3 | VCC 1.65–5.5 V; operating TA −40 to +125°C. Rext minimum 5 kΩ at VCC=2 V, 1 kΩ at VCC≥3 V. No maximum R and no C min/max are specified in this table. Blank maxima are not proof any arbitrarily large value is reliable. |
| p9 §5.11 Figs5-3/4/5 | **Typical** pulse-vs-C curves at 1.8/3.3/5 V, TA=25°C; R curves include 100 and 200 kΩ, C axis ends at 10^6 pF (1 µF). 100 kΩ is within illustrated R range; 2.2 µF is outside illustrated C range. |
| p9 Fig5-6 | Typical K vs VCC for 1000 pF, 0.01 µF, 0.1 µF. Not process/temperature limits; not a 2.2 µF characterization. |
| pp14–15 §8.2.2 and Table8-1 | Selection is by plots. Example R=10 kΩ, C=0.1 µF, tW=1 ms. The reduced model `K=tW/(RC)≈1` is inferred from this example and typical curves, **not an explicit guaranteed formula in Rev E**. |
| p7 §§5.8–5.9 | Timing specifications only for 2 kΩ/28 pF, 10 kΩ/0.01 µF and 10 kΩ/0.1 µF. At 3.3±0.3 V, latter pairs have 100–110 µs and 1–1.1 ms entries. They do **not** license multiplying the limits to 100 kΩ/2.2 µF. Do not call all timing entries typical: some are min/max, but at other R/C points. |
| p5 §5.5 | Rext/Cext leakage ±0.25 µA is specified with B=GND, A=CLR=VCC; this is **not** a complete active timing-node current model. Do not apply it blindly as the only timing leakage. |
| p1; p12 §7.3 | Retriggering extends pulse; CLR can terminate it. A finite single-trigger RC width is not an unconditional safety cutoff. |

**Suitability verdict:** appropriate only as an unqualified long-pulse experiment. Published information does not exclude ~220 ms, but neither establishes its guaranteed min/max nor an independent fault-energy cap. If guaranteed single-shot bounds are mandatory, require vendor limits for the actual R/C/V/T or a separately approved architecture; replacement is out of this task's scope.

## 2. Real component candidate and assumptions

| Input | Value and basis |
|---|---|
| R_TW candidate | **Yageo RC0603FR-07100KL**, 100 kΩ, ±1%, ±100 ppm/°C, 0603, 0.1 W at 70°C, −55 to +155°C. [Manufacturer specsheet, p1](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-07100KL). No footprint/BOM approval implied. |
| C_TW candidate | **Samsung CL31B225KCHSNNE** ordering candidate; manufacturer base **CL31B225KCHSNN**, 2.2 µF, ±10%, **100 V**, X7R, 1206, 3.2×1.6×1.6 mm nominal. [Manufacturer component sheet, Specifications](https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL31B225KCHSNN). Not the obsolete Murata GRM31CR71H225KA88L initially considered. Verify order suffix against supplier approval sheet before procurement. |
| C temperature | X7R class ±15%, −55..125°C; used as screening factor, not a claim about combined voltage/temperature/ageing limits. Manufacturer sheet warns typical data are for design reference. |
| Screening V/T | ASSUMPTION: 3.3 V logic, test 3.0/3.3/3.6 V; −40..125°C, max distance from 25°C = 100°C. Actual mission rail/temp envelope TODO(unverified); below −40°C is outside TI specified range. |
| DC bias | TODO(unverified): effective C over actual pin6-to-pin7 charging waveform, not just rail voltage. High voltage rating does not prove zero bias loss. Manufacturer advertises bias/TCC curves but no guaranteed effective-C bound was obtained. |
| Ageing/leakage | TODO(unverified): cap age after reflow, IR vs T, dielectric absorption, solder/board contamination leakage and timing-node active leakage. |
| K process/V/T | TODO(unverified): no selected-R/C guaranteed K interval. K=1 is an **ESTIMATE**, not a guardband. |
| Heater target | CITED registry `computed.t_cut_s=0.21994`; underlying 2.59 J, 2.17 Ω, 5.4 V, 0.1 Ω shunt, 0.048 Ω FET are planning inputs, not measured thermal guarantees. |

The 100 V capacitor rating here comes from Samsung's own sheet; substitution lists under a discontinued 50 V Murata part must not be used to assign its replacement's voltage rating. Physical fit and assembly status remain open.

## 3. Arithmetic and worst-case ledger

Model: `tW ≈ K × R0 × C0 × f_Rtol × f_RT × f_Ctol × f_CT × f_bias × f_age`, with leakage and dynamic threshold effects not safely reduced to a known factor. A future complete bound would require valid extrema for **every** term, plus output/gate-path delays and a fault model that excludes retriggering. Missing terms are **UNKNOWN**, not zero.

At the screening temperature envelope, resistor drift factor is `1 ± (100 ppm/°C × 100°C) = 1 ± 0.01`. Multiply extremes; do not RSS tolerances for a worst-case claim. Initial tolerance, class temperature and bias factors here form a conditional screening model, not a vendor-guaranteed joint envelope.

Executed output:

```text
COMPUTED planning target = E / ((V / Rloop)^2 * Rwire) = 219.92742 ms (unverified thermal inputs)
ESTIMATE t = K*R*C = 1*100000*2.2e-6 = 220.000 ms
CONDITIONAL passive factors = (1 +/- .01)*(1 +/- .01)*(1 +/- .10)*(1 +/- .15)
ASSUMED bias retention [1.0,1], K=1: 164.95083 .. 283.89383 ms
ASSUMED bias retention [0.9,1], K=1: 148.45575 .. 283.89383 ms
ASSUMED bias retention [0.8,1], K=1: 131.96066 .. 283.89383 ms
GUARANTEED full-system interval: UNKNOWN; repeated triggers allow 100% duty.
```

**Correction to planning record:** recomputing from the registry's input values gives 219.92742 ms, not its stored 219.94 ms. The small rounding/model discrepancy is immaterial to the unqualified target, but the model deliberately does not copy the stored answer. No registry edit made.

| Budget item | Bound / disposition |
|---|---|
| R initial + temperature | Included, conditional screen as above |
| C initial + class temperature | Included, conditional screen as above |
| C bias retention 0.9 or 0.8 | Sensitivity cases ONLY, not measured or specified limits |
| K process, VCC, temperature at candidate | UNKNOWN; blocks guaranteed min and max |
| C ageing, voltage/T interaction, leakage, dielectric absorption | UNKNOWN; blocks complete passive bound |
| Trigger → Q and Q → heater off | TI p7 gives nanosecond propagation at specified loads, but full gate/FET turn-off and actual load unmeasured; not silently counted as zero |
| Thermal minimum-to-cut / maximum-safe energy | UNKNOWN: wire resistance, thermophysical constants, heat loss, restraint, tether, cooling, capacitor droop |
| Repeated input edges / address changes while high | No finite aggregate limit from monostable; hardware safety architecture remains open |

Options: keep R/C TODOs (safest production state, no timing estimate); use this nominal pair **only on a test fixture** (recommended analysis candidate); increase R to raise nominal width (does not close missing K/C limits or establish safe upper energy); replace timing architecture (out of scope). Recommendation flips from bench-only only when a validated minimum-to-cut and maximum-safe window overlaps a defensible circuit timing interval, with retrigger faults separately controlled.

## 4. Risks and qualification gates

Risk order is by consequence; occurrence probabilities are unknown, so no numerical likelihood score is invented.

| Priority / failure | Mitigation or open gate |
|---|---|
| 1: repeated triggers sustain heating, potentially damage hardware | No independent mitigation established by this study; not accepted as safe. Demonstrate and track architecture blocker. |
| 2: pulse too long damages tether/board or FET | No qualified max-safe energy. Instrumented thermal testing mandatory before actuation authorization. |
| 3: pulse too short fails release | Nominal target is not guaranteed even in incomplete passive screen. Establish actual cut window. |
| 4: unexpected start/retrigger on ramp/noise | Test actual power and input sequencing, including clear/brownout. |
| 5: component drift, contamination, assembly variation | Exact MPN approval, measurement, environmental/lot characterization and acceptance margins required. |

Required evidence, in order (test plans, **not tests claimed performed**):

1. Obtain manufacturer confirmation of supported R/C range and **selected-pair** min/max width over V/T/process. Freeze approved capacitor spec and order suffix; characterize C vs actual timing voltage waveform, temperature, AC measurement amplitude, time after reflow and ageing. If vendor cannot guarantee bounds, explicitly choose empirical acceptance policy; sample extrema alone are not a population guarantee.
2. Begin with dummy electrical load, no cutter. Sweep the actual rail envelope (initial matrix 3.0/3.3/3.6 V) and cold/ambient/hot (−40/25/125°C screening only). Use independent R/C corner substitutions, multiple IC/passive lots, calibrated capture of input, Q, capacitor differential voltage, gate and current. Record raw traces, sample count, instrument uncertainty, setup and component serial/lot IDs. Sample count and coverage/confidence are TODO(unverified), not invented here.
3. Single edge followed by held high and held low; pulses at minimum input duration; repeated edges at intervals below/around/above the measured width; worst timing during decoder address change; CLR assertion/release. Expect retrigger extension, and require the fault report to say so rather than count it as a bounded pass.
4. Rail rise/fall/brownout, non-monotonic ramp, floating/reset MCU, input back-power, noise and supply droop with realistic load. Check startup/no-fire state and recovery after partial discharge. Apply leakage/contamination and R/C open/short fault cases under safe current limitation; no arbitrary-MCU safety claim without an independent mechanism.
5. Only under separately approved safety protocol, measure real heater resistance vs temperature, delivered energy `integral(Vwire*I dt)`, capacitor droop, wire/tether environment, adjacent temperatures and cut outcome. Establish distributions and margin for both **minimum reliable cut** and **maximum non-damaging pulse/energy** across cold, pressure, airflow and mounting conditions. No 2.59 J assumption can replace this evidence.
6. Production/fab gate: approved parts/footprints and joint effective-C limits, timing acceptance limits with uncertainty/lot coverage, fault containment, thermal window, and decision record. This document clears none of these gates.

## 5. Verification and remaining TODOs

Fresh worktree isolates other workers' dirty SVG/netlist/analysis files. `git fetch origin --quiet` succeeded. At start:

```text
HEAD          51122419095c4fc6597f81ff6079fecbaa23a33a
origin/master 839129f0dcb65d49e2554894580f00cb7ac037be
HEAD...origin/master: 2 ahead, 0 behind
param_ssot_check: VERDICT: PASS (exit 0)
```

Tests first: six failures because model file did not yet exist. Initial implementation exposed a hand-calculated upper-corner typo and the stored-target discrepancy; independent Decimal multiplication/division confirmed corrected fixtures without changing the model formula. Final focused run: **6 tests, OK**; model exit 0. These tests verify arithmetic and preserve unknown guarantees; they do not simulate or qualify the IC. The parent's prior full-suite report was 1321 passed / 33 skipped / 31 subtests; **not rerun or independently verified here**.

Open TODO(unverified) register: exact MPN/suffix approval and physical fit; mission rail/temp limits; selected-R/C K limits and supported capacitance; joint capacitor bias/T/ageing/IR behavior; active leakage/contamination; gate-path turn-off; retrigger containment; power sequencing; true heater/cut/safe-energy window; statistically justified qualification/acceptance policy. All remain open. No circuit or approved GPIO change was made.
