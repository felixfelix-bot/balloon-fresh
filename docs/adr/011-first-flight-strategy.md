# ADR 011: First Flight Strategy — Single Balloon, Helium, Minimal Variant

## Status

Accepted

## Context

We are ready to transition from design/documentation to hands-on hardware assembly and first flight. Several interrelated decisions need to be made simultaneously:

### Balloon Configuration

The pico ballooning community has 80+ documented flights from 6+ practitioners. All successful long-duration flights (30+ days) used a **single Yokohama balloon**. The page does not label the lifting gas consistently for every flight, so no gas is attributed here beyond the flights where the log states it (see Gas Choice).

Multi-balloon + cut-down configurations offer theoretical redundancy but have **zero successful long-duration precedent** in the community. Jetstream winds at 40,000 ft (150+ km/h) cause tandem balloons to rub and abrade.

### Gas Choice

Ruthroff's published flight log (37 flights, Yokohama balloons), read 2026-12-10:

| Gas | Purity as supplied | Flights logged | Circumnavigations | What the log says |
|-----|--------------------|----------------|-------------------|-------------------|
| Party-store He (US) | label: "not less than 80 % He", balance air | 9 | 0 | JR16, JR18-JR25; the mixed ultra-pure/party-store flight JR31 is **not** in this count |
| Ultra-pure He | 99.999 % (He 5.0) | 3 | 2 | JR28 175 d / 11 laps, JR29 528 d / 32 laps, JR30 2 d 22 h / 0 |
| Hydrogen | not stated on the page | **not established** | **not established** | the page does not consistently label gas per flight; an earlier reading reported ~9 flights / 5 laps, not corroborated by the current page |

Source: https://www.theastroimager.com/picoballoning/pico-ballooning/ (read 2026-12-10)

**These are observational counts, not a causal forecast.** Nine party-store flights
ending early and two of three ultra-pure flights surviving are small, uncontrolled
samples taken across different seasons, payloads, seals and launch sites; the page
itself says the party-store experiment was never repeated enough to be
"scientifically valid". Nothing in this table establishes a success probability for
this project, a purity effect, or a rate advantage for any grade. It supports one
operational conclusion only: fly a certified grade.

**Purity grades are not interchangeable.** He 4.6 = 99.996 % and He 5.0 = 99.999 %
are different grades. The 2/3 observation above is a **99.999 % (He 5.0) sample**; it
is not evidence about He 4.6. Supplier or retail listings quoting ">=98 %" or
"99.6 %" name an unspecified mixture, not a certified 4.6 or 5.0 grade — and they are
not the US party-store sample either, whose dilution is simply unknown.

Hydrogen provides ~8% more lift than helium (1.10 g/L vs 1.02 g/L: 1.10/1.02 ≈ 1.078)
and is cheaper, but:
- Cannot be handled indoors (explosive)
- Requires outdoor-only filling with anti-static precautions
- Requires left-hand thread regulator
- Transport restrictions (ADR hazardous goods)
- Static spark ignition risk

**Helium — nonflammable, not hazard-free.** Helium is inert: it does not burn and
does not form a flammable atmosphere, which is why it is preferred over hydrogen for a
first flight. Nonflammable is not the same as safe. A helium cylinder is a pressurised
vessel, and a damaged, overheated or unsecured cylinder — or one whose fittings are
mishandled — can rupture and release its contents violently. Helium is also an
asphyxiant. Handle it as a compressed gas, not as a benign one:

- **Pressure:** cylinders and regulators are pressure vessels. Use an undamaged,
  upright cylinder secured against falling (chain, strap or stand), a regulator rated
  for that cylinder's service pressure and compatible with helium, and never a
  regulator fitted for another gas. Helium leaks readily through small gaps, so
  leak-check the joints before opening the valve fully.
- **Asphyxiation:** helium can displace the oxygen in an enclosed space, and it has no
  odor that would warn of that displacement. Never breathe from the cylinder or from a
  filled balloon, and do not fill one in a closed room, cellar or vehicle.
- **Ventilation and handling:** follow the supplier's safety instructions for the
  cylinder, fill in an appropriate ventilated area (outdoors or a space with general
  ventilation), and use trained handling for moving, securing and connecting the
  cylinder. **An open door or window by itself does not demonstrate that ventilation is
  adequate** — the space must actually be ventilated, not merely not-sealed. Never fill
  in a closed room, cellar or vehicle.
- **Handling detail:** no oil or grease on fittings, open the valve slowly, secure the
  cylinder before attaching the regulator, and vent or transport cylinders per the
  supplier's instructions. Do not leave a filled balloon or an open valve unattended in
  a sealed space.
- Cylinders may be rented or exchanged; the pressure reducer may be integrated into
  the supplier's filling system (as with Air Liquide ALbee Fly) or bought separately.
- ~7 % less lift than H2 — the same 1.10 / 1.02 ratio read the other way (1 − 1.02/1.10 ≈ 7.3 %);
  the 8 % above uses helium as the baseline ((1.10/1.02 − 1) × 100 ≈ 7.8 %), so the two numbers are a
  denominator/rounding difference, not a contradiction. Negligible with the 32" Yokohama's
  250 g+ gross lift
- **Price: TBD.** No verified per-fill price exists. Any figure quoted earlier in this
  ADR is withdrawn; a supplier quotation must state fill quantity, cylinder and
  deposit/rental, regulator, transport and taxes before a number is used.

### Payload Variant

| Variant | Weight | BMP280 | Notes |
|---------|--------|--------|--------|
| DIY v0.1 | ~15g | Yes (dev board) | Heavy but easy to assemble |
| Minimal | ~8-9g | No | Lightest, max free lift margin |
| Mittel | ~12-13g | Yes | Balanced |

The first flight's primary goal is **range and throughput characterization** across frequencies, not maximum altitude or duration. Horizontal position + temperature data from the radio module itself would already be valuable.

### First Flight Goals

1. Verify LoRa range at 868 MHz (ground test → short flight)
2. Characterize which modulation modes work at what distances
3. Validate power chain (solar → supercaps → LDO → radio)
4. Learn balloon preparation (stretching, sealing, free lift measurement)
5. Practice launch procedure

## Decision

### 1. Single Yokohama 32" Balloon (Valveless)

Use one Yokohama 32" Sphere Balloon per flight. **Order valveless version** (no self-sealing valve). No multi-balloon, no cut-down mechanism.

**Rationale:** Proven across 528-day flights. Multi-balloon adds complexity with no community precedent for success. Our 9-14g payload is well within the single-balloon capacity.

**Valveless choice:** Self-sealing valves are unreliable at altitude (Ruthroff: "The self-sealing nozzle may not self-seal" after deflation/refill cycle). Yokohama sells "no nozzle" versions specifically for pico-balloonists. We heat-seal the neck with an impulse sealer + Kapton tape instead — proven across all 37 Ruthroff flights.

**Multi-balloon research is deferred to mesh-stack Phase 5.** See `mesh-stack/ROADMAP.md`.

### 2. Certified Balloon-Grade Helium (Not Hydrogen)

**Policy (unchanged in substance, now scoped):** a **Yokohama duration flight** uses a
**certified** helium grade — He 4.6 (99.996 %) or He 5.0 (99.999 %) — with a purity
certificate from the supplier, from a Linde, Air Liquide or Messer quotation. Supplier
names are inquiry candidates until a quote exists.

**Scope of this policy.** It governs Yokohama long-duration flights, which is what this
ADR decides. It does **not** grant, extend or reopen permission for anything else:

- **Pre-existing short DecoGlee shakedown exception — preserved exactly as it was.**
  The already-owned party-store helium (and the foil DecoGlee envelopes) remain usable
  **only** for short shakedown tests, as previously recorded. That allowance predates
  this ADR, is governed and bounded elsewhere (`docs/prestretch/PRE-STRETCHING-PROTOCOL.md`
  §B.5 "Party Helium Limitation", `docs/balloon-test-results.md`), and is unchanged by
  this document.
- **No general permission for non-certified gas.** Nothing here makes below-grade
  helium acceptable for a Yokohama flight, and a shakedown does not establish flight
  suitability or qualify a grade.

This section therefore does not create or withdraw a flight authorization. Flight
approval is governed by the flight-readiness process, not by this gas policy.

**Rationale:** Certified helium is a **conservative procurement choice**, not a conclusion
drawn from the sample: it is the nonflammable option, and the evidence above does not
establish a purity effect or a success rate (see Gas Choice). That is an operational
preference, and the log is not evidence for it: the 2/3 observation is a three-flight
He 5.0 sample and says nothing about He 4.6 or about this project.

Below-grade gas is excluded from **Yokohama duration flights**, including:

- party-store helium (US label "not less than 80 %", balance air);
- retail/supplier listings offering ">= 98 %" or "99.6 %" without naming a certified
  4.6/5.0 grade — those describe an unspecified mixture and are **not** proof of a
  4.6 grade, and they are not the party-store sample either;
- any cylinder without a purity certificate on the purchase receipt.

The short DecoGlee shakedown allowance above is a **separate, pre-existing carve-out**
from this exclusion list; it is not an exception this ADR creates, and it is not
available to Yokohama flights.

**Gas procurement sequence:**
1. The pre-existing party-store He remainder stays available only for the short
   DecoGlee shakedown tests (see above); it is not a flight gas and this sequence
   does not extend it
2. Obtain quotations for He 4.6 or He 5.0 with a purity certificate (Linde, Air
   Liquide, Messer) — quantity, cylinder, deposit/rental, regulator, transport, taxes
3. Flight gas is purchased only from an accepted quotation with a named grade
4. Consider switching to H2 in future if cost or flight duration demands it (requires ADR update)

**German sources for He 4.6 / He 5.0 (inquiry candidates, unverified offers):**
- Air Liquide ALbee Fly: https://www.airliquide.com/ (integrated regulator)
- Linde Gas Ballongas: https://www.linde-gas.de/
- Messer Group: https://www.messergroup.com/
- Hornbach/Bauhaus exchange cylinders may quote a purity figure — treat it as unverified until a certificate naming 4.6/5.0 is supplied

### 3. Minimal Variant (~9g) for First Flight

Start with the Minimal variant (no BMP280, no FEM, wire dipole only).

**Rationale:** The first flight goal is range/throughput characterization, not altitude logging. The 9g weight maximizes free lift margin for learning. Horizontal position from WSPR/LoRa reception + radio temperature is sufficient for range estimation. BMP280 can be added in Mittel variant for subsequent flights.

### 4. Yokohama 32" Sphere Balloon 10-Pack (Valveless, Crystal Clear)

Order the 10-pack Crystal Clear variant from https://www.yokohamaballoon.com/ (€105.95).

**Rationale:** €10.60/flight is the cheapest component. 10-pack allows iterative learning across multiple launches. Crystal Clear absorbs less solar IR than colored variants, helping maintain stable internal pressure. Valveless version avoids unreliable self-sealing valves.

**Material note:** Yokohama balloons are Nylon/PE laminate (NOT metalized foil/Mylar). Despite foil having better theoretical gas barrier properties, nylon/PE vastly outperforms in practice due to stretchability, thermal cycling tolerance, and superior seam construction. See `docs/balloon-options-analysis.md` for material comparison.

## Consequences

### Immediate
- Order: Yokohama 32" 10-pack (€105.95) + certified He (quotation pending, price TBD) + heat sealer (~€15) + Kapton tape (~€5)
- Build: Minimal variant tracker on protoboard with ESP32-C3_Mini_V1 + LoRa2021
- Test: Range test on ground first, then DecoGlee short flight (existing party-store He allowance), then Yokohama flight on certified gas

### Deferred
- Multi-balloon research → mesh-stack Phase 5 (see `mesh-stack/ROADMAP.md`)
- Hydrogen consideration → future ADR if needed
- BMP280 altitude logging → Mittel variant for second flight
- FEM + directional antennas → V2 upgrade path

### Cost Summary

| Item | Cost |
|------|------|
| Yokohama 32" Crystal Clear 10-pack (valveless) | €105.95 |
| Certified He 4.6 / He 5.0 (quotation required) | TBD |
| Heat sealer (impulse) | ~€15 |
| Kapton tape | ~€5 |
| BMP280 + supercaps + passives + wire | ~€12 |
| **Total to first flight** | **TBD — gas line open** |

The earlier "~€30-50" gas line and the "~€175-195" total are withdrawn: neither was a
quotation, and a gas price cannot be stated until quantity, cylinder/deposit/rental,
regulator, transport and taxes are quoted.

## Key References

- Ruthroff (37 flights): https://www.theastroimager.com/picoballoning/pico-ballooning/
- KI4MCW (31 flights): https://sites.google.com/site/ki4mcw/Home/pico-balloonery
- K9YO beginner guide: https://sites.google.com/view/picoballoonsbyk9yo/beginners-guide
- Yokohama Balloon shop: https://www.yokohamaballoon.com/
- Air Liquide ALbee: https://www.airliquide.com/
- Balloon flight lessons: `docs/balloon-flight-lessons.md`
- Balloon options analysis: `docs/balloon-options-analysis.md`
- Balloon test results (DecoGlee): `docs/balloon-test-results.md`

## DECISIONS — evidence correction, 2026-12-10

Scope: this ADR plus the matching safety/scope edits in `bom/BOM.md` and
`docs/flight/first-flight-checklist.md`, and a single evidence-pointer note in
`docs/prestretch/PRE-STRETCHING-PROTOCOL.md` §B.5 — all in this branch. The B.5
note is a cross-reference only; it changes no procedure in that section.

1. **Purity-grade attribution.** He 4.6 = 99.996 % and He 5.0 = 99.999 % stay as the
   two accepted flight grades (policy unchanged). The Ruthroff 2/3-circumnavigation
   observation is bound to a **He 5.0 (99.999 %)** sample; it is not evidence about
   He 4.6, and was not extended to it. Rejected alternative: presenting "industrial
   helium" as one grade — the two grades are distinct and the source tested the
   higher one.
2. **Observational counts are not a forecast.** The previous "0 % / 67 % / 55 %"
   rate column and the "higher circumnavigation rate in limited data" rationale were
   removed. Evidence: the page states the party-store experiment was never repeated
   enough to be scientifically valid; the samples differ in payload, season, seal and
   site. Retained only the operational conclusion "fly a certified grade". What would
   change the answer: a controlled comparison of the same rig across grades.
3. **Hydrogen counts withdrawn, not replaced.** The page's flight table does not label gas
   consistently per flight (several table rows carry no gas field, while narrative sections
   do), so no hydrogen flight count or circumnavigation total is asserted here. The earlier
   ~9 flights / 5 laps figure (55 %) is not corroborated by the page and is labelled as an
   earlier reading, not deleted silently. Rejected alternative: re-deriving a different
   total from a partial reading — a replacement count would be as unsupported as the one it
   replaced.
4. **">=98 %" is not a 4.6 grade.** Retail/exchange-cylinder figures (Bauhaus/
   Hornbach) are listed as unverified inquiry candidates, never as He 4.6, and never
   equated with the US party-store sample whose dilution is unknown.
5. **No invented prices.** The "~EUR 5-10 per fill" and "~EUR 30-50 / ~EUR 175-195"
   totals are withdrawn. Gas cost is TBD pending a quotation covering quantity,
   cylinder + deposit/rental, regulator, transport and taxes. Rejected alternative:
   keeping a planning number with a caveat — an unquoted unit price in an ADR reads
   as evidence.
6. **Safety wording.** "Inert, zero explosion risk / can be handled indoors" replaced
   by nonflammability **plus** pressurized-cylinder rupture risk, asphyxiation risk in
   enclosed spaces, supplier safety instructions, appropriate ventilation, trained
   handling, secured cylinders and a regulator rated for the cylinder service pressure
   and compatible with helium. Two absolutes were removed deliberately: (a) helium
   "cannot … explode" — it does not burn, but a pressurized cylinder can rupture;
   (b) that an open door/window proves
   adequate ventilation — ventilation must be actually adequate, and a trained operator
   judges it. Rejected alternative: keeping "can be handled indoors" — true only with
   ventilation, and it read as unconditional.
7. **Shakedown exception preserved and separated.** Remaining party-store helium stays
   restricted to short DecoGlee shakedown tests. That allowance is **pre-existing and
   governed elsewhere** — `docs/prestretch/PRE-STRETCHING-PROTOCOL.md` §B.5 ("Party
   Helium Limitation") — and this ADR only cross-references it: it creates no new
   permission and no new flight authorization. Certified He 4.6/5.0 is scoped to
   Yokohama duration flights.
8. **Price inconsistency fixed.** The Immediate section quoted the Yokohama 10-pack at
   €96.95 while §4 and the BOM say €105.95; aligned to €105.95 (the BOM figure).
