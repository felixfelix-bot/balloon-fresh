# Should the balloon repurpose its ESP32's Wi-Fi for spectrum measurement?

**Status:** analysis note, 2026-12-18. Answers the operator's question: *we already fly an
ESP32 — could its unused Wi-Fi become a spectrum-measuring instrument, and would that
measurement be sellable?*

**Relates:** ADR-038 (Wi-Fi/BT is **never enabled**; the `-1U` U.FL connector is left
unpopulated), ADR-034 (band split: 433 down / 2450 up), ADR-155 (ESP32-S3 is the fleet
MCU), `docs/MONETISATION-STRATEGIES.md` (derived metrics fit; raw I/Q does not),
`docs/analysis/sdr-rx-survey-option.md`

---

## The short answer

**The idea is sound in principle, but it collides with an existing operator decision, and
the collision has to be named before any of this can proceed.**

Two facts decide it:

1. **ADR-038 already decided the Wi-Fi/BT radio is never enabled and the U.FL connector is
   left unpopulated.** That was your own decision (2026-10-07: *"can we leave out the
   esp32's wifi and bluetooth to save power and weight?"*). An ESP-SDR capture *is*
   enabling that radio — so this is not a free "use what's already there"; it reopens
   ADR-038.
2. **The firmware tree currently contradicts ADR-038** — measured while answering this:
   `tracker/firmware/sdkconfig` line 1280 has `CONFIG_ESP_WIFI_ENABLED=y`, while
   `sdkconfig.defaults.esp32s3` line 14 and `sdkconfig.defaults` line 6 say `=n`. A
   tracked `sdkconfig` overrides the defaults. **The Wi-Fi stack is compiled in on the
   tracked configuration today.** That is a defect in its own right, independent of this
   idea, and it is fixed in the same change as this note.

## What the power budget says (the reason ADR-038 exists)

ESP32-S3 datasheet v2.2, Table 5-7 (via ADR-038 D3):

| mode | current |
|---|---|
| Wi-Fi RX | **88–91 mA** |
| Wi-Fi TX 802.11b @ 21 dBm | 340 mA peak |
| BLE TX | 335 mA peak |

The v9 budget average is **0.388 W** (`docs/POWER-BUDGET-V9-D2BE.md`). Wi-Fi RX at 3.3 V is
**0.300 W — 77 % of the entire average budget** while it is on. Duty-cycled:

| duty | average | share of budget |
|---|---|---|
| 1 % | 0.9 mA / 3.0 mW | 0.8 % |
| 5 % | 4.6 mA / 15.0 mW | 3.9 % |
| 10 % | 9.1 mA / 30.0 mW | 7.7 % |
| continuous | 91 mA / 300 mW | 77 % |

So a **short, duty-cycled scan** (1–5 %) is affordable — 0.8–3.9 % of the power budget.
A continuous capture is not. That is the same shape as the SX1280's ranging windows: a
scheduled, small duty cycle.

## What could actually be measured and sold

`docs/MONETISATION-STRATEGIES.md` already worked the storage side: raw I/Q is 15× over
the 8 MB budget for a single survey — a ground-lab tool, not a flight instrument. But it
also measured that **derived metrics fit comfortably**:

| product | per 40 h | % of 8 MB |
|---|---|---|
| GNSS C/N0 + position, 1/min | 192 kB | 2.4 % |
| + 32-bin noise floor per band | 499 kB | 6.2 % |
| + peak list (8 peaks × 4 bands) | 1,114 kB | 13.9 % |

**That is the only flyable version of the idea:** the ESP32 does a short Wi-Fi scan at a
low duty cycle, computes *numbers* (noise floor per bin, a peak list), logs them compactly,
and the bytes go down the existing LR2021 telemetry. Not I/Q, not a spectrum analyser — a
noise-floor and peak list, next to the GNSS C/N0 the board already records.

## The honest verdict

- **As a "free" repurpose of existing hardware: no, not while ADR-038 stands.** Enabling
  the radio is what ADR-038 decided not to do; calling it free would silently undo a
  recorded decision.
- **If you want it, ADR-038 needs an explicit amendment** — and the amendment should say
  the radio is enabled *only* as a scheduled, duty-cycled survey (1–5 %), with a power
  re-budget, and that the U.FL antenna path is populated. That is a small, honest change,
  not a reversal.
- **The measurement it could add is real but modest:** noise-floor/per-band occupancy at
  12 km is a novel dataset; whether anyone pays for it is unmeasured. It sits in the same
  "derived metrics" bucket that already fits the 8 MB budget.

## Also recorded: what I did not change

- **No ADR written** for enabling Wi-Fi. That is the operator's decision to take, and
  ADR-038 is the record it would amend.
- **No flight payload proposed.** The ESP-SDR 2.4 GHz ground-site survey (separate note)
  needs no flight change.
- **No purchase.**

## Reproduce

```bash
# the contradiction
grep -n ESP_WIFI_ENABLED tracker/firmware/sdkconfig tracker/firmware/sdkconfig.defaults.esp32s3 tracker/firmware/sdkconfig.defaults

# the budget
grep -n "0.388\|88\|340" docs/POWER-BUDGET-V9-D2BE.md docs/adr/038-wifi-bt-disabled.md | head

# the storage math
sed -n '70,100p' docs/MONETISATION-STRATEGIES.md
```
