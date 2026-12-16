# Cut timer substitution — safety OPEN

Before source commit: `d823cfdbd16fa321bc94321440976a9ba48d5c49` (normal merge of the existing timer implementation into the analysis-only branch).
After source commit: `d38056fd543f429bbfd7fb36fc285387c63932ff`.
Both images are actual KiCad 9.0.9 `sch export svg` output with identical viewBox `1520 35 160 185` and a white background; PNGs rendered with rsvg-convert. Original schematic puts this column beyond its A2 paper boundary; viewport adjustment exposes existing geometry, not redrawn circuitry. Some inherited annotation overlap remains.

Rev F pp2/10 S6: 1 TRIG, 2 GND, 3 SET, 4 DIV, 5 V+, 6 OUT; all six used, no invented unused pins.
Table 1 p13: R_MDIV1=1M 1% V+ to DIV; R_MDIV2=523k 1% DIV to GND; DIVCODE5, NDIV32768, POL0.
R_SET=336k 1% to GND, 100n supply bypass. 220.20096ms nominal, **211.459–229.075ms** with 1% resistor and 3% IC limits. The analysis's 212.53–227.94ms assumes 0.5%, not the requested 1% implementation.
The custom land follows vendor S6 drawing 05-08-1636 (Rev F p26): 0.95 pitch, 2.62 row centres, pads 1.22 x 0.62, 1.40 inner gap. It is not the stock DBV/DCU land. No board edited.

RED: new two-test suite failed on old part and pin mapping before implementation. GREEN: 50 pytest tests pass (including 25 candidate gates); cut-channel standalone G1–G15 passes. Netlist exports with inherited annotation warning. Pad-map remains exactly 15 known defects (8 shunt pad, 2 radio assignment, 1 tied outputs, 4 missing MCU endpoints), no new category; see pad-map-after.txt.

No arming gate, aggregate re-fire bound, or SET-open fault closure. Single R_SET does not implement the proposed parallel-leg mitigation; both-open remains unbounded in that proposal. 336k is not E96; the divider values are E96. No purchases, measurements, actuation or safety closure.
