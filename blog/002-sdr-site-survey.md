# Site-surveying the air with an ESP32 SDR: what the radio band looks like before you build

> Every TollGate has to pick a band and a channel. This is how to look at what is already there
> — with a €0 receiver on hardware we already own.

date: 2026-12-18

## The question nobody asks before building

We have spent a lot of effort on the link budget: what is the path loss, what is the antenna gain,
what is the sensitivity. All of that assumes **the band is empty**. It often is not.

A 2.4 GHz link in a city has to share with hundreds of WLANs. A 433 MHz link shares with weather
stations, car remotes, and every other ISM device in range. A TollGate deployed without looking
first is betting that the spectrum is quiet — and the failure mode is silent: the radio works, the
link degrades, and nobody knows why.

A site survey is the cheap answer. It is the RF equivalent of checking the weather before you go
outside.

## Why now: the ESP32 can be an SDR

For years, an SDR meant a €30 dongle. That changed in 2026.

**ESP-SDR** (`github.com/ESPARGOS/esp-sdr`) exposes raw I/Q samples from the WiFi radio on ESP32
family chips. It turns an existing ESP32 into a receive-only software-defined radio — no extra
hardware.

**W1700K-SDR** (`github.com/h0m3us3r/w1700k-sdr`) does the same thing to a consumer WiFi 7 router,
at 320 Msps — a full real-time spectrum and occupancy view with its own analyser.

And **lr2021-sdr** (`github.com/SAMS0N1TE/lr2021-sdr`) goes further: an undocumented ROM command
makes the Semtech LR2021 — the same chip the balloon flies — hand out 16-bit I/Q, receive-only.

## What is actually usable in practice

The honest constraints, measured:

**ESP-SDR** — receive-only; the PLL only locks around 2.4 GHz (1.85 GHz on some chips); burst
capture except on the S3, which streams continuously at 15.6–250 kS/s. GPL-3.0. It is an
undocumented debug path — treat it as a bench tool, not production.

**W1700K-SDR** — 2.4/5/6 GHz only, but with a real occupancy tool: 320 Msps, 262,144-point FFT at
100 fps, per-channel occupancy computed on the radio's own DSP cores.

**lr2021-sdr** — the only one covering 433 MHz. 125–500 kS/s 16-bit I/Q over SPI. But it needs a
second MCU as a bridge, and its I/Q volume (4–16 Mbit/s) is 3–11× a 1.4 Mbps link — so it is a
measurement tool, not a telemetry path.

## Where the survey matters, for each TollGate

The three TollGate flavours all face the same question, but on different bands.

### The balloon variant

The balloon flies **433 MHz downlink / 2.45 GHz uplink** (ADR-071, ADR-153). The 2.45 GHz uplink
is the band to survey before choosing a ground station site: it is shared with WiFi and the
SX1280 ranging radio.

What a survey tells you: is 2.45 GHz busy at the mast site? Which channels? Is there a clear spot
across the band for the FLRC link? A 2.4 GHz occupancy map from even a single ESP32 at the site is
enough to avoid the obvious collisions.

433 MHz is harder — it needs a receiver that covers it. The LR2021's own RSSI scan is a cheap
proxy: the same radio that must work, stepped across the band. It is not a spectrum analyser,
but it measures the exact metric that matters (signal energy at the frequency you will use).

### The ESP32 TollGate variant

The original ESP32 TollGate is a **WiFi captive portal hotspot** (ADR-001). Its band is 2.4 GHz by
definition — and 2.4 GHz is the band with the most congestion.

A site survey here is not optional. A captive portal in a busy 2.4 GHz environment is asking to
be drowned out. An ESP-SDR scan from the same ESP32 that will host the portal measures exactly what
the portal will face: which channels are occupied, how much energy each carries, and what the
noise floor is.

### The OpenWrt TollGate variant

An OpenWrt router is already a WiFi device — it can scan its own band. But the scan an OpenWrt
radio offers is usually a *join-and-measure* scan, not a spectrum survey: it reports networks, not
energy. For an occupancy picture you want a raw scan, which `iw dev wlan0 scan` can approximate,
or a proper SDR on the router's antenna.

The point is the same: know the band before you deploy into it.

## How to do a site survey with an ESP32 (the short version)

1. **Pick the band you will use.** For a 2.4 GHz link: 2400–2483.5 MHz. For 433: 433–435 MHz.

2. **Get a receiver that covers it.**
   - 2.4 GHz: an ESP32 with ESP-SDR firmware, or a W1700K if you have one.
   - 433 MHz: an LR2021 with lr2021-sdr, or a cheap RTL-SDR/Airspy with a 433 antenna.

3. **Capture.** ESP-SDR gives you an on-chip FFT spectrum (256–2048 bins) — much lighter than raw
   I/Q and enough for occupancy. Run it for a few minutes at a time, repeated across a day.

4. **Read the occupancy.** For each bin, the question is not "what is the peak" but "what fraction
   of time is there energy above the noise floor". A single strong burst does not matter; a
   continuously occupied channel does.

5. **Record what you did.** Frequency, bandwidth, gain, antenna, time, location, duration. Without
   those the measurement cannot be repeated — and a survey you cannot repeat is a claim, not
   evidence.

6. **Write it down where the operator will find it.** A survey that lives in a chat log is lost.

## The rule

**Measure the band before you choose the channel.** A site survey costs an afternoon and an
evening of reading; a wrong channel costs the deployment. The hardware is already in your drawer.

## What we are not claiming

- The SDR is receive-only. It cannot tell you whether your transmitter will interfere with anything
  — only what is already there.
- It is uncalibrated. It says "busy" and "quiet", not "-87 dBm". For absolute power you need a
  calibrated instrument.
- The ESP-SDR path is undocumented and GPL-3.0. It is a bench tool.
- A survey at one time of day is not a survey. Band occupancy changes.

## Next

The handover document for context windows working on TollGate is
`docs/handovers/HANDOVER-SITE-SURVEY.md`. It carries the measurements, the open questions, and
the specific thing each TollGate variant should measure.

## Links

- [ESP-SDR](https://github.com/ESPARGOS/esp-sdr) — ESP32 raw I/Q
- [W1700K-SDR](https://github.com/h0m3us3r/w1700k-sdr) — WiFi 7 router at 320 Msps
- [lr2021-sdr](https://github.com/SAMS0N1TE/lr2021-sdr) — LR2021 raw I/Q
- [SDR survey option analysis](../docs/analysis/sdr-rx-survey-option.md)
- [Monetization strategies](../docs/analysis/monetization-strategies.md)
