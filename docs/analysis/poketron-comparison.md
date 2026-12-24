# Poketron vs the balloon base station — what (if anything) is worth copying?

**Status:** analysis note, 2026-12-18. Answers the operator's four questions:
*find it on GitHub · how does it compare to our base station · anything worth copying ·
worth using in our base station?*

**Source constraint, stated first:** there is **no GitHub repository**. Searches of
GitHub's repository index for `poketron` return exactly one hit — `hisea/poketron`, an
unrelated 2017 Elixir Pokémon-Go bot. No Sirius Business org, no user, no code search
(that API needs auth). `poketron.org` links **only** `./CERN-OHL-W-2.0.txt`; its HTML, CSS
and JS reference no repository, no source archive, no download. So **every fact below comes
from the vendor's own marketing page**, and the licence is a promise, not a shipped design.

> This matters for the licence question directly: CERN-OHL-W-2.0 §1.4 defines *Covered
> Source* as Source **explicitly made available** by the licensor. Publishing the licence
> text without the design files does not make anything available to you. **There is
> currently nothing to copy, only something to read.**

---

## 1. What it actually is

| | Poketron | balloon base station (v2) |
|---|---|---|
| class | repairable computer + power bank + comms device | radio modem / ground station PCBA |
| compute | **Raspberry Pi Zero 2 W** (Linux, microSD) + "small always-on controller" | **ESP32-S3-WROOM-1U** (bare-metal / IDF) |
| size | **120 × 80 × 31 mm** | **62 × 50 mm** netlist, unrouted |
| mass | **~400 g incl. batteries** | tens of grams |
| power | **2 × 21700 Li-ion**, USB-C 1.5/3 A, power-bank out | VIN_GS 9–18 V → TPS62163 5 V |
| radios | LoRa 868 MHz +22 dBm (L4.2); optional **LTE eSIM + GPS + 30 MHz–2 GHz wideband RX** (R1) | **2 × LR2021** (433 RX / 2450 TX), **+ Ethernet host uplink decision (ADR-166)** |
| display | 3.7″ touch e-paper, camera, speaker, 2 mics | none |
| enclosure | 3D-printed, M3, no glue, **IP67 target — explicitly "not yet tested"** | none yet |
| licence | CERN-OHL-W-2.0 **claimed**; no source published | own repo |

**They are not the same kind of object.** Poketron is a 400 g battery-powered Linux
appliance with a screen. The base station is a bare radio modem that has no OS, no display,
no battery, and expects a host. Comparing them feature-by-feature would be meaningless —
what is worth comparing is the **architecture**, and there the difference is real:

- **Poketron has a separate always-on controller** so the device works with the Pi switched
  off. **We have no such thing** — and we don't need one, because our ESP32-S3 *is* the
  always-on controller. ADR-155 chose a single MCU precisely to avoid a second brain.
- **Poketron is a battery device.** We are a **solar/supercapacitor** device on the flight
  side and mains/PoE-class on the ground side. ADR-006/047 forbid lithium on the payload.

## 2. What is genuinely worth copying — ranked

### 2.1 Worth taking: the *idea* of explicit power-state supervision (high value / low effort)

Poketron's one architecturally interesting line is: *"A small always-on controller runs the
power bank and power-up on its own, so the device works even with the Pi switched off."*
Translated to us: **the payload should be able to power-cycle the radio without the MCU
being healthy.**

We are **partly there and partly not**:

- **Have:** `ADR-006` — ADC on GPIO0 measures supercap voltage; firmware aborts TX below
  3.0 V; voltage goes in the telemetry packet.
- **Have not:** a **GPIO-controlled** power-cycle path for any radio. Measured on
  `v11_pinmap.reg`: the F33 PA rail `/F33_VCC` is selected by the **3-pin jumper `J_VCC`**
  (pin 1 `/VSCAP`, pin 2 `/F33_VCC`, pin 3 `+3V3`) — a **manual, mechanical** choice at
  assembly, not something firmware can toggle. The two LR2021s sit on `+3V3` directly
  (`U2.5`, `U3.1`). `grep` for a load switch / PMOS / P-FET on the radio rails returns
  **nothing**, while ADR-057/060 already require an external load switch on the TCXO rail.
  So today, a wedged radio can only be recovered by its `RESET` GPIO — which is useless if
  the MCU is wedged — or by powering the whole board down.

**The gap worth closing:** a small load switch (or a supervisor IC) on the radio rail, so a
hung radio can be cycled by hardware, not by a firmware call that may never run. That is the
one genuinely portable lesson from Poketron, and it is about **two parts and a GPIO**, not
an architecture.

### 2.2 Possibly worth taking: a fuel-gauge-style *energy* telemetry field (medium / low)

Poketron's pack has a fuel gauge. We already send pack voltage (`voltage_mv` in
`telemetry_packet_t`). A coulomb-counter would be more precise but adds a part and a
calibration; **voltage plus known load is enough for our budget model.** Not worth it.

### 2.3 Not worth taking: repairability, modular boards, M3/3D-printed enclosure

These are excellent properties for a **ground** product and irrelevant to a flight payload
where the enclosure is gram-budgeted and the board is potted or bagged. For a *ground
station* they are worth remembering, but our ground station is a PCBA in a box, not a
serviceable appliance.

### 2.4 Definitely not: e-paper, camera, LTE eSIM, 21700 cells, IP67

- **21700 cells:** one cell is ~60–70 g — **three times our entire payload budget.** The
  whole Poketron is ~400 g. Not a comparison, a different category.
- **E-paper / camera / mics:** mass, and power, and no observer at 12 km.
- **LTE eSIM:** already analysed separately (ADR-164/165) — peak current and topology are
  the blockers, not the idea.
- **IP67:** their own page says *"Not yet tested"*; and dust/water ingress is not a
  stratospheric failure mode (low pressure and cold are).

## 3. The "Radio R1" wideband receiver — the interesting part

A **30 MHz–2 GHz wideband receiver** is the one Poketron feature that overlaps our problem,
because we have spent several sessions on exactly "can we sense the band in flight?" The
honest ranking for a balloon:

| option | mass | power | verdict |
|---|---|---|---|
| **(a) RTL-SDR-class chip** | dongle + host | 0.5–1.5 W typical | **no** — exceeds our *entire* 0.388 W average budget |
| **(b) dedicated wideband receiver IC** | IC + matching | depends, needs ADC/DSP | **only if a real mission need exists**, and needs its own power/mass qualification |
| **(c) LR2021 raw I/Q (undocumented)** | **zero — already fitted** | RX 5.7 mA | exists (verified), but **4–16 Mbit/s vs a 1.4 Mbps link** |

Also note the band: **30 MHz–2 GHz does not cover our 2.45 GHz uplink.** A wideband receiver
built to that spec would miss the one band we transmit on. So it is not a substitute for
the LR2021 in either direction.

**Verdict:** the wideband receiver is the right *idea* for a ground-side survey tool and the
wrong *part* for a sub-20 g payload. The already-merged conclusions
(`sdr-rx-survey-option.md`, `esp32-wifi-spectrum-reuse.md`) stand unchanged, and this
project does not overturn them.

## 4. Is it worth using in our base station?

**No — not as a design source, for two independent reasons:**

1. **Nothing is published.** There is no schematic, no PCB, no BOM, no firmware. The licence
   text on the site grants rights over *Covered Source* that was never made available.
   Copying a block diagram is not copying a design.
2. **Wrong domain.** Even if the files appeared tomorrow, a 400 g battery appliance with a
   Pi, a screen and an eSIM shares almost no constraints with a 62 × 50 mm ethernet-uplinked
   radio modem. The parts that *would* transfer — power supervision, a load switch — are
   common practice and cheaper to derive ourselves.

**What I would do instead of copying:** adopt the one architectural idea (§2.1) as a
candidate change to the flight board (hardware radio power-cycle), and treat Poketron as
**prior art to cite**, not a design to fork.

## 5. The risk the consultant flagged, and I agree with

> A marketing site with a licence file and no repository is indistinguishable from a
> project that has not published anything yet.

Concretely: claims like "IP67 target, not yet tested", "~400 g estimate", and a 30 MHz–2 GHz
receiver with no part number are **unfalsifiable as published**. Building on them transfers
unverified premises into a design — the exact failure mode this repo has a rule against
(*"measuring beats asserting"*). If the operator wants to pursue it, the first step is to
**ask Sirius Business for the source**, and until it arrives, cite the site as marketing.

## 6. Reproduce

```bash
# no GitHub source
env NO_PROXY='*' curl -s "https://api.github.com/search/repositories?q=poketron" | head -40
# site links only the licence
curl -sL https://poketron.org/ | grep -oE 'href="[^"]*"' | sort -u
# our own power supervision state
grep -n "Brownout\|GPIO0" docs/adr/006-supercapacitor-power.md
grep -n "EXTERNAL LOAD SWITCH" docs/adr/057-flrc-drift-strategy.md
```

**Not decided here:** no part added, no BOM change, no purchase. The load-switch idea in
§2.1 would need its own card and an ADR.
