# Base-station executable power ledger

**OPEN — partial operating-data budget, not regulator selection or hardware readiness.**
Baseline `aa0bc9750fb9b8ba8fd9388b4f0434604c076fee` (PR801 and PR805 included).
Fresh origin/master worktree verification: HEAD and origin/master equal that hash;
`git rev-list --left-right --count HEAD...origin/master` = `0 0`;
`python3 scripts/param_ssot_check.py` = PASS. Parameter authority is
`docs/ssot/parameters.json`. No circuit, schematic or PCB is changed here.

## Reproduction / what the gate does NOT prove

```sh
python3 scripts/base_station_power_budget.py --check
python3 scripts/base_station_power_budget.py > docs/analysis/base-station-power-budget/scenarios.json
python3 scripts/base_station_power_budget.py --check --require-complete # expected exit 2: incomplete
python3 -m pytest tests/test_base_station_power_budget.py tests/test_power_budget_active_commit.py -q
python3 docs/analysis/base-station-power-budget/render.py
```

The first command validates bookkeeping, **not completeness**. The explicit
completeness request refuses all present populations. Regulator approval is always
false in this analysis version: closing unknowns requires reviewed new evidence and
an updated contract, not inserting zeroes into the unresolved ledger. This is not a
thermal, transient, protection, layout, ERC/DRC or fabricated-board qualification.
CI runs the validator and tests as blocking steps and normal pytest discovers both
suites. Active `.githooks/pre-commit` runs the budget gate before fab overrides;
the gate exports indexed inputs and tests those, so an unstaged repair cannot hide
a staged exclusion. No bypass environment variable is provided.

## Decisions and arithmetic

* Preserve 9–18 V, both LR2021 channels with **one** small/F33 population each,
  ESP32-S3 and the required SX1280 ranging function (ADR151/156/159). Do not count
  small and F33 on one channel simultaneously. Channel 1 = 433 MHz, channel 2 =
  2450 MHz. RX/RX, RX/TX, TX/RX, TX/TX and startup combinations are enumerated;
  reverse-role TX is a conditional stress scenario, **not firmware permission**.
* Model the existing MCU LDO topology conditionally; small modules use 3.3 V radio
  LDO, F33 uses **direct 5 V**, a required proposed path not emitted by v2 today.
  Reject supply substitution: the cited 5 V F33 current cannot be reused at 3.3 V.
  Existing v2 emits small radios only and omits SX1280/Ethernet; omission does not
  establish absence. No claim is made that this model is the shipped netlist.
* Sum current only on each rail; calculate load watts, then add `(5−3.3)*I`
  LDO heat to obtain the **known** 5 V input watts. LDO ground current remains
  unknown. Under these assumptions F33 RX + F33 TX + Wi-Fi TX gives **1.263 A**
  and **6.315 W known subtotal**, with **0.6035 W MCU LDO heat**. Small/small
  gives 0.396 A and 1.980 W with 0.0697 W radio LDO heat. These use small-radio
  DCDC RX; internal LDO RX is a different condition (9.3 mA sub-GHz, 11 mA 2.4G),
  not covered by the default scenarios. Firmware must establish DCDC mode before
  applying those rows. F33 2.4G RX assumes bypass ON; bypass OFF is 42 mA and
  likewise outside the default mode contract.
* NiceRF less-than figures are in the **Typ** column, not guaranteed maximum
  bounds. Espressif calls 355 mA a peak at specified conditions; it is not an
  all-peripheral, all-temperature, startup guarantee. Every main-ledger maximum
  stays null. No engineering margin is invented to turn operating data into maxima.
* Pump is an independent upstream VIN branch: ADR151's 2 A continuous / 5 A for
  10 ms **design** envelope is not a measurement and not part of the 5 V current.
  `source_current` converts electronics watts with explicit VIN and efficiency
  only; without efficiency it returns null, and total source current stays null.
  Source protection loss, tracker rails and shared impedance are still unbounded.

Recommendation: preserve the higher-input-voltage replacement direction from the
prior review, but **do not select a 2 A/3 A part from these subtotals**. MCU LDO
thermal loss needs a separate design response even if upstream capacity increases.
No purchase, routing or fabrication release follows from this PR.

## Actual assembly and auxiliary evidence

The station's required SX1280 is **not safely identified as E28**. Local EBYTE
`docs/modules/e28-2g4m27sx/E28-2G4M27SX_UserManual_v1.2.pdf` §2.2 gives 580 mA TX,
14.5 mA RX at nominal 3.3 V (Typ; TX instantaneous), but `PROVENANCE.md` identifies
SX1281 and removes ranging. `docs/analysis/radio-assembly-evidence.md` records the
older manual conflict. Neither bare SX1280 current nor this E28 row can silently
close the station ranging ledger.

ADR139 accepts plain NiceRF LoRa1280 for **flight v10**, not an established station
BOM. `docs/modules/lora128x/LoRa128X_Series_Datasheet_Rev2.2.pdf` §4 has 26 mA typ /
30 mA Max TX at 3.3 V, 12.5 dBm and <10 mA RX in Typ; TCXO variant differs. We
retain these as machine-readable **conditional auxiliary evidence**, explicitly
not station-selected, and do not add them to the subtotal. A table Max with these
conditions is not a guaranteed assembly envelope at all temperatures/startup.

Pressure-core `MEASUREMENT-REPORT.md` identifies two MS5611-01BA03 at 3.3 V and two
4.7 kΩ I²C pullups. Vendor `docs/modules/ms5611/MS5611-01BA03.pdf` p3 gives 1.4 mA
typ during conversion each: conditional simultaneous contribution **2.8 mA** plus
up to `2*3.3/4700 = 1.404 mA` if both bus lines held low. Final integration/duty is
unresolved; these are retained as conditional evidence, not silently zeroed or
substituted with the much smaller one-sample/s average.

ADR159 retracts the PHY-only/native-RMII premise and does not select the SPI
MAC+PHY. It also leaves pan/tilt motor/driver and IMU/encoder choices open. These,
LEDs/pullups/dividers/interface loads, LDO Iq, converter losses and startup/inrush
remain mandatory named unknowns. The unresolved rows cannot be deleted without
breaking validation. Unknown rail assignments remain explicit `unassigned`.

## Sources and provenance

Reuses the private committed evidence review at
`b2a7f2b29ad8dc09ce6a5c842129c3ef288f5062:docs/analysis/source-voltage-evidence/REPORT.md`
(read-only branch; not edited). Relevant extracted vendor texts are copied byte for
byte in `vendor/`; SHA256SUMS pins them. The primary NiceRF PDFs remain at
`docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf` §4 and
`docs/f33-module/LoRa2021F33-2G4-datasheet-v1.1.pdf` §6. Espressif source:
https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf
v1.8 §6.4.1/Table 6-4. **Citation correction:** the prior report says §6.6; the
actual saved vendor v1.8 is §6.4.1. Measurements at 3.3 V/25°C, TX 100% duty;
RX CPU idle and peripherals disabled. Reproduce extraction with `pdftotext -layout`.

## Next exact evidence, in order

1. Station ranging assembly MPN/revision, proof it is SX1280 with ranging, connector
   assembly and selected supply. Obtain assembly TX/RX/startup envelopes, not IC-only.
2. Select Ethernet MAC+PHY and tracker motor/driver/IMU populations, assign each rail;
   reconcile pressure-core integration, indicator/pullup/divider and interface BOM.
3. For each fitted population, specify simultaneous modes, radio DCDC/bypass settings,
   power level, durations, startup capacitance, rail tolerance, ambient and guaranteed
   maximum or justified measured envelope. Include LDO ground current.
4. Quantify converter efficiency/Iq at 9–18 V, source pump/tracker overlap and droop,
   then close LDO thermals and source protection before converter selection.

## Verification

Test-first RED: importing the nonexistent calculator failed collection; then 17
budget/staged tests passed. Real index negative controls reject deleted SX1280 even
with a repaired worktree, and reject F33 assigned to 3.3 V. `--require-complete`
exits 2 as intended. `make test-unit`: 94 passed. Chart is generated from the same
calculator and was visually checked: no clipped/overlapping labels; unknowns have
no invented bar length. Cross-family review and hardware qualification are not
claimed. A fresh read-only reviewer (`tier/worker-heavy`, served family not
verified) found no blocking/major issue; its MCU enumeration observation was fixed:
CLI now emits 108 scenarios across Wi-Fi TX/RX/startup and channel modes.

Full CI-command local attempt: 1152 passed, 57 skipped, 5 failed (396 s). Failures
were missing pcbnew in subprocesses (RF port, RP2040 identity/pad controls),
`test_pr673_review_fixes::test_blocked_readiness_does_not_emit_bare_result_pass`,
and stale-tree hook checkout with a locally modified `.githooks/pre-commit`.
This is **not a full-suite pass**. Pristine-baseline rerun is tracked separately;
these failures must not be hidden by this change or described as all green.
