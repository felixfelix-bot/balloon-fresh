# HANDOVER — SDR site survey for every TollGate variant

> **Paste this document into a new context window as the opening brief.**
> It gives: what is decided, what is measured, what is NOT measured, and the specific
> questions each TollGate variant should answer next.

**Date:** 2026-12-18
**Author:** manager profile (balloon-hermes group)
**Status:** proposal + measured constraints. **No decision record yet** — that is for the track that
picks this up.

---

## 1. The idea in one paragraph

An SDR is now free software on hardware we already own: ESP-SDR on an ESP32, W1700K-SDR on a
consumer WiFi 7 router, lr2021-sdr on the LR2021 the balloon already flies. All three are
**receive-only**. The proposal is to use them for a **site survey** — measure what is already in
the band before choosing a channel — across **all three TollGate implementations**: the balloon,
the ESP32 captive-portal variant, and the OpenWrt variant. It is NOT a telemetry link and NOT a
flight payload.

## 2. What is decided already (do not re-litigate)

- **The SDR is not a balloon telemetry path.** It is receive-only, does not demodulate FLRC/LoRa,
  and its I/Q (4–16 Mbit/s) is 3–11× the ~1.4 Mbps balloon link. See
  `docs/analysis/sdr-rx-survey-option.md` (merged 2026-12-18, master).
- **ESP-SDR/W1700K do not cover 433 MHz** — PLL floor ~1.85 GHz and lowest LO 2.081 GHz. They
  cover the **2.45 GHz uplink** only.
- **`lr2021-sdr` does cover 433** (measured to ~100 MHz and 2.74 GHz, beyond the datasheet
  150–2500 MHz) — but it needs a second MCU as a bridge and its I/Q cannot be stored on the
  flight board (8 MB PSRAM = 4–16 s; no SD, no external flash).
- **"Pay to suppress" is out** (legally extortion-shaped, destroys data credibility). The two
  surviving monetization shapes are the latency embargo and the contribution pool — see
  `docs/analysis/monetization-strategies.md` §3–4, §9.

## 3. The three TollGate variants and their bands

| variant | what it is | band | what to survey |
|---|---|---|---|
| **balloon** | ESP32-S3 + LR2021, ADR-071/153 | **433 MHz downlink, 2.45 GHz uplink** | 2.45 GHz at the ground site; 433 via LR2021 RSSI scan |
| **ESP32 TollGate** | WiFi captive portal hotspot (ADR-001), 2.4 GHz | **2.4 GHz** | the exact channel the portal will use |
| **OpenWrt TollGate** | router-based | **2.4/5 GHz** | occupancy around the AP's channel |

**Read the relevant ADRs before designing anything:** ADR-001/110 (TollGate over LR2021 — the
balloon variant is LR2021, NOT WiFi), ADR-071/153 (band split), ADR-155/156 (ESP32-S3 is the
fleet MCU).

## 4. Measured constraints (do not invent numbers — these are measured)

From the three repos' own READMEs (fetched 2026-12-18):

**ESP-SDR** (`ESPARGOS/esp-sdr`, GPL-3.0-or-later)
- receive-only; PLL locks ~2.4 GHz (5 GHz on C5); 1.85 GHz floor on ESP32/C2/C3/S2/S3
- burst I/Q on all chips; **continuous I/Q only on S3** at 15.625–250 kS/s (decimated from 16 MS/s)
- on-chip FFT spectra (256–2048 bins) — the cheap path for occupancy
- undocumented debug path; parts AI-generated

**W1700K-SDR** (`h0m3us3r/w1700k-sdr`, MIT except driver)
- MT7996 radio, AN7581 SoC; 2.4 (MT7976) / 5 / 6 GHz (MT7977); LO 2.081–2.748, 4.647–7.509, 4.707–7.576 GHz
- 40/80/160/320 Msps 14-bit I/Q; occupancy per 64th of sample rate; 10 GbE transport
- **not useful below 2 GHz** — cannot see 433

**lr2021-sdr** (`SAMS0N1TE/lr2021-sdr`, MIT, LR2021 ROM 1.24)
- undocumented ROM command → 16-bit I/Q at 125–500 kS/s over SPI at 26.67 MHz
- measured tone-over-noise at 100/103/106 MHz and 2600/2740 MHz (beyond datasheet)
- needs a host MCU bridge (ESP32-P4 in their setup); transmit bursts also exist but are
  **not part of the balloon use case**
- LR2021 RX current 5.7 mA @ sub-GHz (datasheet Rev 2.1)

**Our own board (v11):** ESP32-S3-WROOM-1U-**N8R8** = 8 MB flash + 8 MB octal PSRAM; **no SD, no
external flash**; SX1280 ranging at 2.4 GHz; MAX-M10S GNSS; MS5611 baro.

## 5. What each variant should do next (concrete)

### A. Balloon ground station (2.45 GHz + 433)

1. At a candidate mast site, run **ESP-SDR on an ESP32-S3** for 5–10 minutes, repeated at different
   times of day. Record: frequency, bandwidth, gain, antenna, time, location.
2. Use the **on-chip FFT spectra** for occupancy (256–2048 bins), not raw I/Q — lighter and enough.
3. For 433, use the **LR2021's own RSSI scan** stepped across the band — the same radio that must
   work. (An RTL-SDR with a 433 antenna is the alternative.)
4. Write the survey where the operator will find it: `docs/analysis/` with the reproduce command.

### B. ESP32 TollGate (2.4 GHz captive portal)

1. The portal's radio is **already a scanner** — `esp_wifi_scan_start()` gives the network list.
   But that is a join-scan, not an occupancy measurement. For occupancy, ESP-SDR is the upgrade.
2. Measure the channel the portal will use, before deployment.
3. **Open question for this track:** is an ESP-SDR scan possible in the same firmware as the
   captive portal, or does it need a second ESP32? (ESP-SDR is a separate firmware image today.)

### C. OpenWrt TollGate (2.4/5 GHz)

1. `iw dev wlan0 scan` gives AP-level data, not energy. A raw scan or an attached SDR is needed for
   occupancy.
2. **Open question:** does any OpenWrt package give per-channel energy without a full survey?
3. The router is mains-powered and has an antenna — the cheapest place to run a long survey.

## 6. The blog post

`blog/002-sdr-site-survey.md` — written for the operator to publish. It explains the idea for all
three variants without exposing internal repo paths beyond the docs links.

## 7. What is NOT decided — do not assume

- **No ADR exists for this.** If the track decides to adopt the site-survey idea as a requirement,
  write one.
- **No flight payload is proposed.** The balloon SDR case is ground-side only.
- **No purchase is needed.** Every survey can be done with an ESP32 already in the drawer.
- **No calibration.** The SDR says "busy"/"quiet", not absolute dBm.
- **No 433 coverage from ESP-SDR/W1700K** — they do not reach it.

## 8. Where to start

```bash
# the analysis that decided "not telemetry"
cat docs/analysis/sdr-rx-survey-option.md

# the monetization context (why SDR is not a data product either)
cat docs/analysis/monetization-strategies.md

# the blog post for the operator
cat blog/002-sdr-site-survey.md

# the band split
grep -n "433\|2450" docs/adr/153-*.md | head
grep -n "INV-2" docs/adr/071-ground-station-gateway-design-basis.md
```
