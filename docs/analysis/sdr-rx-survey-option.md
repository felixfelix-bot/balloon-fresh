# SDR-by-ESP / W1700K as a measurement or telemetry tool for the balloon

**Status:** analysis note, 2026-12-18. Answer to the operator's question: *"Would this SDR
stuff be useful for performing measurements & collecting telemetry on the balloon?"*

**Verdict:** **No for telemetry; yes only as a 2.4 GHz bench/site survey receiver.**
Neither tool reaches 433 MHz, which is the balloon downlink.

**Relates:** ADR-071 (gateway band split: ground RX 433 / ground TX 2450),
ADR-153 (two LR2021 per duplex node), ADR-118 §3 (SX1280 2.4 GHz ranging),
ADR-034 (no 868), ADR-137 (no RF on our laminate), ADR-155 (ESP32-S3 is the fleet MCU)

---

## 1. What the two tools are (fetched 2026-12-18 from their READMEs)

| | **ESPARGOS/esp-sdr** | **h0m3us3r/w1700k-sdr** |
|---|---|---|
| hardware | any ESP32-family chip (undocumented I/Q debug path from the Wi-Fi radio) | Gemtek W1700K Wi-Fi 7 router (MT7996 radio, AN7581 SoC) |
| direction | **receive-only** | **receive-only** |
| tuning | 100–6000 MHz accepted, **PLL locks only ~2.4 GHz** (5 GHz on C5); ESP32/C2/C3/S2/S3 reach down to **~1.85 GHz** via the 5/6 LO divider | 2.4 GHz (MT7976), 5 GHz and 6 GHz (MT7977); LO ranges **2.081–2.748**, 4.647–7.509, 4.707–7.576 GHz |
| bandwidth | burst I/Q; continuous I/Q only on S3 at **15.625–250 kS/s** (decimated from 16 MS/s) | 40/80/160/320 Msps, 14-bit; occupancy tool |
| transport | USB or UART, 2 Mbaud line protocol | 10 GbE (5 GbE at reduced packing) |
| licence | **GPL-3.0-or-later**; parts AI-generated | MIT (kernel driver GPL-2.0-only) |
| what it gives | raw samples + on-chip FFT spectra | raw samples + 262144-pt FFT at 100 fps + occupancy |

## 2. Why it cannot be a telemetry link

1. **Both are receive-only.** No transmitter, no modulator. There is no uplink and no
   acknowledgment, so neither can be the link. It could only *observe* one.
2. **Neither demodulates FLRC or LoRa.** They deliver I/Q. Our telemetry is LR2021 FLRC; the
   demodulator that can decode it is the LR2021 itself, which we already have.
3. **The band is wrong.** ADR-071/ADR-153 set the ground station to **receive on 433 MHz**
   (`LR2021 #1 RFI_LF`) and transmit on 2450 MHz (`LR2021 #2 RFO_HF`). ESP-SDR's PLL floor is
   ~1.85 GHz; W1700K's lowest LO is 2.081 GHz. **Neither reaches 433 MHz.** They cover only
   our 2.45 GHz *uplink* band.
4. **Not an instrument.** No calibration, no absolute power scale, no antenna factor. Good
   for "what is in the air / how busy / how strong relative", not for "the link was −112 dBm".

## 3. Where it *is* useful: 2.4 GHz coexistence survey

The one band both cover is the **2.45 GHz uplink** (ground TX → balloon RX), and the
flight's **SX1280 ranging** radio at 2400 MHz (ADR-118 §3, `U_E28`). That is exactly the
band where a site survey matters:

- **W1700K** has the strongest tool: live 320 Msps with a built-in `occupancy` per 64th of
  sample rate / per Wi-Fi channel, and a SoapySDR module for GNU Radio.
- **ESP-SDR** is the €0 trial: the station already carries an **ESP32-S3** (ADR-155, the
  fleet MCU), and the S3 is the **only** chip with continuous I/Q (15.6–250 kS/s) — enough
  to see whether 2.4 GHz is busy at a candidate site, not enough to characterise a signal.
- Caveat: ESP-SDR is an undocumented debug path, GPL-3.0, partly AI-generated, and
  burst-limited on every chip except the S3.

## 4. What to use instead for the 433 MHz downlink

- **The LR2021's own RSSI scan** — same radio that must work, no I/Q, but the honest
  measurement for link quality.
- **A cheap 433 MHz-capable receiver** (RTL-SDR / Airspy class) at the station if real
  spectrum evidence is wanted — a separate receiving antenna, never on the positioner
  (ADR-071 D3 shares one positioner between the two band antennas).
- Neither tool should be used for the 433 link, and **no SDR goes on the balloon**: mass,
  power, an extra RF path, and it cannot close the link anyway.

## 5. Reproduce / evidence

```bash
# our band split
grep -n "433\|2450" docs/adr/153-*.md | head
grep -n "INV-2\|INV-4" docs/adr/071-ground-station-gateway-design-basis.md

# the tools' tuning limits (their own docs)
#   esp-sdr:  https://github.com/ESPARGOS/esp-sdr  -> docs/rx-controls.md
#   w1700k:   https://github.com/h0m3us3r/w1700k-sdr -> "Tuning" row of the feature table

# the fleet MCU that could run esp-sdr
grep -n "ESP32-S3" docs/adr/155-*.md | head -3
```

## 6. Not decided here

No board change, no new part, no purchase. If a 2.4 GHz site survey is wanted before a mast
deployment, that is a bench task using an existing ESP32-S3 and the ESP-SDR firmware — a
separate card, not this note.
