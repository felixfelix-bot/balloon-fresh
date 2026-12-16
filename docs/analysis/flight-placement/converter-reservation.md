# U_HUB_CVT: reservation blocked by the external-panel input specification

> **RESOLVED 2026-12-16 as a DERIVATION, not an operator question.** The panel
> envelope this document asked for was already in the repository — the cells are
> weighed (`docs/analysis/MEASURED-MASSES.md`) and the array topology is in
> ADR-049. `harvester_envelope.py` derives it and screens candidates. The one
> number that is genuinely still an assumption (startup floor under load) is
> labelled as such rather than asked of the operator, who cannot know it either
> without a wing measurement. See §"Derived envelope" below.

## Verdict

**No flight converter part or complete cell is selected in the inspected authority/source.**
The precise upstream blocker is **OPEN-26: specify the external hub panel's electrical
input envelope at the converter connector** (cell series/parallel configuration and
part, minimum loaded/startup voltage, maximum cold open-circuit voltage and maximum
available input power over the allowed mounting/illumination envelope). Without that
contract, choosing a harvester and a numeric courtyard is speculative. This is not a
request to choose a base-station regulator, delete storage, or shrink the placeholder.

## Pinned trace (2026-12-15)

- Fetched `origin/master`: `839129f0dcb65d49e2554894580f00cb7ac037be`.
  PR828 remains OPEN at `f647d25cab670d7097cc1f69c9d1fcd92cb1ce8b`;
  PR819 remains OPEN at `8db04cace66df61421e4cc2ebe178e45dd67ff34`.
  This note uses PR828's existing `population-reconciliation.json` and measurements,
  not a new whole-board audit. PR828 was clean; ownership could not be established
  exclusively from process/PR inspection, so work is isolated on
  `pr/flight-converter-reservation`, based on that exact PR828 head.
- At PR819, `tracker/hardware/schematics/flight_board/build_v11_sch.py`,
  `v11_components()` lines 235–258, imports `B.V10_COMPONENTS`; minimum-relay removes
  only `U_C` and `U_LORA1280`. It does not choose a converter.
- Imported `build_flight_sch.py` lines 2969–2974 explicitly specify
  `HUB_PV input (part TODO(unverified))`. Lines 2841–2845 define a placeholder
  pin map, and lines 3209–3213 explicitly say **14 unassigned lands, OPEN-26**.
- The emitted `minimum-relay/v11_minimum_relay.net` and PR828 JSON agree:
  U_HUB_CVT has only three connected endpoints and no output connection to storage.
  Source netlist SHA256:
  `450fe35983d8d45ce5e7d8003c82757db8bd138b1a21489e76d3ca5bfcc21a4d`.
- **Accepted ADR129 D3** is the decisive flight authority: external panel, connector
  and bypass diodes on the hub; existing converter *input pads* retained. It explicitly
  leaves cell count, mounting plane and **harvester part OPEN-26**. Thus two bypass
  diodes and a five-pin connector do not establish an accepted two-cell source rating.
- ADR051 §2.1 requires the independent hub string, not a wing-string tap. Its text
  remains **Proposed**. §2.2 discusses BQ25570 and expressly identifies the input-power
  blocker, with LTC3105/SPV1040 only unverified alternatives. ADR050's TPS63060
  discussion concerns the **wing-array charge path**, not U_HUB_CVT. Neither that
  candidate nor a base-station regulator is an identity for this footprint.
- Historical `docs/fab/D12-VIALESS-GND-FRAGMENTS.md` calls pin 2 “BQ25504 GND”.
  This is contradicted by the vendor pin table below; a routing annotation is not a
  selected BOM or authority to reinterpret the generator.

## Present versus real pad functions

Present PCB and minimum-relay source both use
`Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.1x1.1mm`.
The JSON counts **17 distinct numbered copper pads**, not the historical “18 pads”.

| Pad | Present PCB/source | TI BQ25504, if it were proposed (NOT selected) |
|---|---|---|
| 1 | HUB_PV_P / PV_P | VSS ground — incompatible with present positive input |
| 2 | GND | VIN_DC — incompatible with present ground |
| 3 | HUB_PV_N / PV_N | VOC_SAMP, MPPT divider input — not a negative supply |
| 4 | unassigned | VREF_SAMP, sampled reference capacitor |
| 5 | unassigned | OT_PROG, temperature threshold selection |
| 6, 7, 8 | unassigned | VBAT_OV, VRDIV, VBAT_UV |
| 9, 10, 11 | unassigned | OK_HYST, OK_PROG, VBAT_OK |
| 12, 13 | unassigned | AVSS, VSS; connect to thermal pad |
| 14, 15, 16 | unassigned | VBAT storage, VSTOR boost output, LBST switching node |
| 17 (EP) | unassigned | thermal pad; ground connections required |

**Required production pad map: unknown until an exact part/package is selected.**
The BQ25504 comparison disproves identification by package resemblance; it is not an ECO.
BQ25570 is instead a **20-lead RGR, 3.5 × 3.5 mm body** and cannot use this 16-lead
map. Neither device is a drop-in three-terminal converter module.

## Vendor checks and conditional cell requirements

Direct TI PDFs checked (not search snippets):

1. [BQ25504 datasheet](https://www.ti.com/lit/ds/symlink/bq25504.pdf),
   **SLUSAH0G, August 2023**, Table 6-1 p5, §7.3 p6, §11.1 p28.
   Recommended VIN 0.13–3 V after startup, VBAT 2.5–5.25 V and maximum input power
   **300 mW**; absolute peak input power **400 mW** (§7.1) is not an operating target.
   The flight 5.4 V bank-top intent is outside its recommended VBAT range.
2. [BQ25570 datasheet](https://www.ti.com/lit/ds/symlink/bq25570.pdf),
   **SLUSBH2G, March 2019**, device information p1, §6.1/6.3 p5.
   Recommended VIN up to 5.1 V and maximum input power **400 mW**, absolute peak
   input power 510 mW. ADR051's illustrative 61.2 cm² vertical panel peak is
   approximately **1.15 W** (§2.2), already above both limits. This is a conditional
   model, not the missing accepted panel rating. Its advertised 110 mA output is
   the buck-output specification, not proof of available charging power.

For scale only, a **BQ25504 implementation** requires more than the IC: 22 µH boost
inductor between pins 2/16; at least 4.7 µF input capacitor between 2/1; at least
4.7 µF plus 100 nF local VSTOR bypass between 15 and ground; 10 nF low-leakage
VREF_SAMP capacitor; MPPT divider, OV/UV threshold dividers and any used battery-good
threshold network; storage at VBAT with at least 100 µF equivalent capacitance;
explicit temperature/status tie-offs. Values above come from Table 6-1 and §7.3,
not an approved flight BOM. Actual voltage-bias, cold, saturation and leakage ratings,
thresholds, reverse-current behavior and bank/load connection still need design.
Do not count existing F33 C_BULK/C_HF or the distant storage bank as these local caps.

TI §11.1 requires short/wide power paths, local output caps first (100 nF then
CSTOR), input cap next, inductor next; short high-impedance divider connections and
separate signal returns to AVSS. The PowerPad is not to be used as the power-return
path. TI also recommends no ground pour near voltage-setting resistors/sample-hold
capacitor and careful cleaning against leakage. These rules require a complete local
cell and explicit copper constraints, not just an IC courtyard. They are conditional
BQ25504 rules, not authority to route this unselected device. BQ25570's optional buck
stage brings its own inductor/output network if used; no such stage is selected here.

## Reservation / next decision

| Quantity | Defensible result |
|---|---|
| Existing placeholder courtyard polygon | 15.3301 mm² (library geometry only) |
| Existing placeholder bbox | 4.19 × 4.19 mm; PCB (40.805,53.905)–(44.995,58.095) mm |
| Qualified replacement IC courtyard | **unknown** |
| Complete converter-cell area / side allocation | **unknown**, not zero or 15.3301 mm² |
| Mandatory support component count / final pad map | **unknown**, topology-dependent |

Retain current geometry as historical evidence, but do not use it as a fit allowance.
The upstream envelope is now DERIVED (§ below), so the next step is part selection
against that filter — not another question. Then qualify the complete
charging/storage interface, support BOM, vendor land pattern and cell layout before
packing. No board, schematic, storage, routing, thickness or legacy artifact is
changed by this note.

## Derived envelope — the panel specification OPEN-26 asked for

The cells are **measured**, not assumed: `docs/analysis/MEASURED-MASSES.md` records
0.440 g (small) and 1.382 g (large) on two separate balances, agreeing within 2 %.
ADR-049 fixes the topology at **3 cells per wing × 4 wings = 12 in series**.
`pico-balloon-solar-survey.md` gives 0.5 V/cell and 6.0 V nominal for the array.

`harvester_envelope.py` (reproducible, tested) computes:

| quantity | value | basis |
|---|---:|---|
| cells in series | **12** | ADR-049 wing topology |
| nominal array Voc | **6.0 V** | 12 × 0.5 V |
| cold array Voc | **7.2 V** | +20 % at −55 °C, QRP Labs U4B manual |
| worst-case Voc to clear | **9.0 V** | 7.2 V plus a stated +25 % guard |
| startup floor | **2.60 V** *(assumption)* | bank must start below delivered voltage |
| loaded floor | **2.60 V** *(assumption)* | same, until measured on a wing |
| average input power | **0.388 W** | repo average array power |
| peak handled by bank | 6.15 W | the array never supplies the radio peak |

**Every candidate must clear:** `VIN(abs max) ≥ 9.0 V`, `VIN(startup) ≤ 2.6 V`,
`VIN(operating min) ≤ 2.6 V`, input power ≥ 0.388 W.

### This also disqualifies the historical identity on INPUT range, not just pinout

The placeholder was annotated as a BQ25504. Its `VIN` range is **0.13–3.0 V**
datasheet class, so it cannot accept a **6.0 V nominal / 9.0 V worst-case** array at
all. That is a second, independent reason to reject it: the pin table already
disproved the footprint match, and the input range disproves the suitability even
if it had matched. `test_harvester_envelope.py` asserts this refusal so the two
defects stay separate and neither gets "fixed" by the other.

**What is still genuinely open** (and why it is not an operator question): the
**startup and loaded floors are assumptions at 2.60 V**. Nobody can state them from
memory — they need a wing measured under load, at low illumination, which is a
bench measurement. Until then the filter is honest about carrying them.

## Candidate screen, 2026-12-16 — one envelope pass, no qualified part

`harvester_envelope.py` now consumes `harvester-candidates.json` and prints a
verdict per part; `test_harvester_envelope.py` asserts the verdicts. The added field
`vout_charge_max_v >= 5.4 V` encodes the battery-free bank (ADR-006/ADR-047, no
lithium per ADR-051 §2.5), so a part that handles the array but cannot reach bank
top is refused rather than waved through on input merit.

| MPN | VIN abs max | startup | oper. min | in-power | charge ceiling | verdict |
|---|---:|---:|---:|---:|---:|---|
| **LTC3129IUD#PBF** | 18 V | 2.42 V max | 1.92 V | 1.08 W† | 15.75 V | **PASS** |
| SPV1050TTR | 20 V | 2.8 V max | 0.15 V | unverified | 5.3 V | REFUSED |
| LTC3331EUH#PBF | 19 V | 3.0 V | 3.0 V | 0.25 W‡ | 5.0 V | REFUSED |
| BQ25504 | 3.0 V | 0.33 V | 0.13 V | 0.3 W | 5.25 V | REFUSED |

Every rating above is from a page fetched during this session, not a search
snippet: [LTC3129 DS](https://analog.com/media/en/technical-documentation/data-sheets/3129fc.pdf)
(electrical characteristics: start-up 2.25 V typ / 2.42 V max, input range 1.92–15 V
back-driven, VOUT adjust 1.4–15.75 V; absolute max VIN/VOUT −0.3 to 18 V),
[SPV1050 DS](https://www.st.com/resource/en/datasheet/spv1050.pdf) (Table 2 IN_HV 20 V;
cold start 2.6 V typ / 2.8 V max buck-boost; VEOC trimmable to 5.3 V; "up to 70 mA" out
with no input-power figure → that field stays `null` and the screen refuses it),
[LTC3331 DS](https://www.analog.com/media/en/technical-documentation/data-sheets/3331fc.pdf)
(harvester input is a **buck, 3.0–19 V**; abs max 19 V with a 20 V clamp; 50 mA /
1.8–5 V out; supercap balancer 2.5–5.5 V but its float voltages are battery floats).

† LTC3129 input power is bounded from the **output** rating (200 mA × 5.4 V); since
Pin ≥ Pout this is a conservative lower bound, not a measured input rating.
‡ LTC3331 likewise: 50 mA × 5 V.

Also rejected on facts, not preference: **MAX20361** (SRC 0–2.5 V, abs max 6 V),
**ADP5091/5092** (VIN abs max 3.6 V, BAT_TERM 2.2–5.2 V), **SPV1040** (operating
0.3–5.5 V, so no 9.0 V margin), **LTC3105** (VIN abs max 6 V), **LTC3588-1** (VIN
2.7–20 V but a **buck** with output options only to 3.6 V, so it cannot reach a 5.4 V
bank) and **LTC3106** (1.5–5 V input). BQ25570 stays rejected as recorded.

### The honest verdict: PASS here is an envelope pass, not a charger

The LTC3129 clears all five numbers, and that is all it clears. Two limits must be
stated with it:

1. **The word "supercapacitor" does not appear in the LTC3129 datasheet.** It has no
   charge-termination comparator, no storage over-voltage guard, no output disconnect
   or reverse-blocking guarantee, and no charging profile. Holding a 5.4 V bank at
   5.4 V via the FB divider is a *regulator* function. Bank inrush, back-feed into the
   array at low light, and balancer behaviour for 2 × 2.7 V are **undesigned and
   unmeasured**. It is a candidate for the input/regulation envelope, not "a
   supercapacitor charger that has been shown to work".
2. **−40 °C to 125 °C junction, and the cold case is −55 °C.** The 9.0 V check is a
   stress margin against the abs-max, not a guaranteed-operation claim. The cold end
   of the flight profile lies outside the guaranteed range for every part screened.

Land area: ADI drawing 05-08-1700 puts the UD16 land pattern at 0.50 mm pitch with
3.50 mm pad extent — roughly **12.3 mm² for the IC alone**, against the placeholder's
15.3301 mm² library polygon. That does **not** include the 10 µH inductor, input/VCC/
output capacitors or the MPPC/FB dividers, and the drawing states no courtyard. The
"complete cell is unknown" row above therefore stands: nothing here is a fit claim.

Availability: LTC3129IUD listed Production at ADI (1 ku $4.47) and Newark
(qty 1 $10.43, 12-week lead time) — both pages fetched.

**Next step is a bench measurement, not a purchase:** wing under load at low light to
fix the 2.60 V floor, then a supercap charge test with the LTC3129 to see whether the
missing charge management is tolerable or disqualifying.

