# ADR-159 — The base station is a radio modem, not a network switch; Ethernet is the host uplink

- **Status:** accepted (architecture); interface selection **blocked on the LR2021 second-transceiver
  layout** (ADR-153) and on the ESP32-S3 re-layout (ADR-155)
- **Date:** 2026-12-09
- **Relates:** ADR-155 (ESP32-S3), ADR-156 (one MCU on the combined board), ADR-153 (two LR2021 for
  full duplex), ADR-137 (no RF on our laminate), ADR-150 (inflator + radio on one board)

---

## 1. The question, in three parts

The operator asked three separate things, and they do not have the same answer:

1. **Put an Ethernet port on the base station** so a pair of base stations with a balloon between
   them act like a transport / range extender / switch for devices plugged into that port.
2. **Make the base station a shield for a Banana Pi**, so multi-WAN bonding runs on the Pi and the Pi
   talks to the balloons through the base stations.
3. **Perhaps the base station should instead be a controller** for the antenna tracker and the
   radios, exposing them over Ethernet.

**(2) and (3) are right. (1) as stated is not, and the numbers say why.**

## 2. The measurement that settles it

The balloon link is a LoRa/FLRC radio, not a mesh radio with Ethernet-scale capacity. Measured in
this repo, with the numbers already recorded:

| configuration | measured | source |
|---|---|---|
| RP2040, 2.6 Mbps FLRC air rate, 255 B payload | **1,377 kbps RX** | `docs/rp2040/esp32-vs-rp2040-rx-analysis-2026-07-27.md` |
| RP2040, effective throughput incl. overhead | **1,797 kbps** (69 % of PHY) | `docs/rp2040/mcu-assessment-rp2040-vs-esp32.md` |
| ESP32-C3, unoptimised | ~800 kbps | same |
| Theoretical ceiling, air-time limited | ~2,540 kbps | same |

**1000BASE-T Ethernet is 1,000,000 kbps. The link delivers ~1,400.**

That is a ratio of roughly **1 : 700**. A single TCP stream over a lossy 1.4 Mbps half-duplex-class
radio path will not exceed a few hundred kbps of goodput once retransmission and the
store-and-forward hop are accounted for. A device plugged into that Ethernet port sees a link that
negotiates 1 Gbps and then delivers less than a 1998 ADSL line.

**So "treat it like a switch" is not achievable, and the failure mode is the worst kind:** the
physical layer negotiates high, so every client assumes broadband, and the disappointment is
silent until traffic starts.

## 3. Decision

**The base station is a radio modem.** It exposes a *transparent link*, not an Ethernet segment.
Ethernet is the **host interface between the base station and a real computer** (the Banana Pi), not
a client-facing LAN port.

```
        client LAN            ┌──────────────┐   LoRa/FLRC   ┌──────────┐
   ┌───────────────┐          │  BANANA PI   │◄──── balloon ─►│ far base │
   │ ordinary LAN  │◄── 1G ──►│  router +    │      ~1.4Mbps  │ station  │
   │ devices       │          │  WAN bonder  │                └──────────┘
   └───────────────┘          └──────┬───────┘
                                     │ 100BASE-T  (modem uplink, ~3% utilised)
                              ┌──────┴───────┐
                              │ BASE STATION │  ESP32-S3 + PHY + LR2021 + tracker
                              └──────────────┘
```

The Pi owns the LAN, the routing, the NAT and the bonding. The base station owns the radio, the
tracker and the antenna. **The seam between them is Ethernet, and that seam is 100 Mbps against a
1.4 Mbps radio — 70× headroom, which is exactly what you want at a modem boundary.**

This is the same split as a DSL or LTE modem: the modem does not switch your LAN and does not route
your traffic. It presents a link. Your router does the rest.

## 4. Why the Banana Pi is the right host, and what it changes

The M4 Zero class of board carries **two Gigabit Ethernet ports**. That is the enabling fact for
multi-WAN bonding, and it is a capability the base station cannot provide at any sensible cost:

- one port faces the LAN / clients,
- one port faces the base station's radio modem,
- additional WANs (a second base station, a cellular modem, a wired uplink) bond on the Pi.

Bonding across two balloon links is genuinely useful: it converts two ~1.4 Mbps paths into an
aggregate with per-packet scheduling, which is what makes a link usable for anything interactive
despite each path being poor.

**Therefore: do not make the base station a shield.** A shield constrains the host mechanically,
electrically and in pin budget, and locks the radio to one SBC family. The base station is better as
a **free-standing powered box with an Ethernet jack and a power jack**, which any host can use — a
Banana Pi, a laptop, an OpenWrt router, or a field laptop with no Pi at all. That also keeps the
option of a Pi-less deployment for a single-link site.

Mechanical note: "shield" was the operator's word for *"the Pi is the computer, the board is the
peripheral"*. That relationship is adopted; the Arduino shield **form factor** is not.

## 5. What Ethernet costs on an ESP32-S3, stated plainly

The ESP32-S3 has an **internal MAC but no PHY**, and ESP-IDF supports **RMII only** — MII is
explicitly not supported (`esp_eth` documentation, ESP-IDF v6.1). So:

| item | consequence |
|---|---|
| External RMII PHY required | e.g. LAN8720A / DP83848 class, ~3×3 mm QFN, plus 25 MHz crystal or clock out |
| **9 RMII signals** | REF_CLK, TX_EN, TXD0, TXD1, RXD0, RXD1, CRS_DV, MDC, MDIO |
| PHY magnetics + RJ45 | either an integrated-magnetics jack (~16 × 21 mm, dominates the board) or a MagJack |
| **Board area** | the RJ45 + magnetics is **larger than the entire remaining base station board** (62 × 40 mm, currently 23 parts) |

This is not a small addition. It reframes the base station: the board grows, or it becomes two
boards (radio head + interface board). **The honest cost is that the 62 × 40 mm single board is no
longer the right shape** once Ethernet, two LR2021s (ADR-153), the tracker interface and the
ESP32-S3 are all present.

## 6. The tracker controller, which is the genuinely good part of the idea

The operator's third clause — *"a controller for the antenna tracker and for the radios so that they
can be exposed over Ethernet"* — is the strongest idea in the question and should be adopted
literally:

- **Tracker:** pan/tilt steppers, limit switches, and an IMU/encoder readout exposed as a control
  interface. This turns a hand-aimed Yagi (Tier 0b in
  `docs/analysis/tier0-accessible-ground-station.md`) into a remotely steerable ground station
  without needing a PC at the antenna.
- **Radios:** both LR2021s (ADR-153) plus the SX1280 ranging radio, exposed as separate logical
  interfaces so the host can run one link and range on the other.
- **Ethernet:** carries all of it as a few TCP/UDP ports. At 1.4 Mbps of radio traffic, the control
  plane is free.

**A base station that aims its own antenna is worth more than one that switches packets it cannot
carry.** That is the project's real gap: nothing in the repo currently closes the loop between the
radio link quality and the antenna pointing.

## 7. What this does NOT change

- **ADR-137 stands.** No RF on our laminate. The PHY's magnetics are not RF in that sense — they are
  a wired interface — but the *radio* antennas still connect at the purchased module.
- **ADR-153 stands.** Full duplex still needs two LR2021s, so the interface board must carry both.
- **ADR-155/156 stand.** One ESP32-S3 owns the board.
- **No board becomes orderable from this ADR.** It is an architecture decision, and it *increases*
  the work on the base station by adding a PHY, a jack and a tracker interface.

## 8. Consequences, and what would change the answer

**Consequences:**
1. Base station outline must be re-derived; 62 × 40 mm will not hold PHY + jack + 2× LR2021.
2. The `J_SWD`-only external interface becomes `J_ETH` + `J_PWR` + tracker connector.
3. Firmware gains an Ethernet netif and a link-layer bridge between the PHY and the radio, which is
   a real bring-up task, not a driver install.
4. The Banana Pi becomes a **documented supported host**, not a requirement.

**What would change the answer:**
- If the balloon link were replaced by something delivering ≥100 Mbps (it cannot be; the air-time
  ceiling is ~2.5 Mbps at 2.6 Mbps FLRC), the switch framing would become viable.
- If a single-link site proved to need no Pi, the free-standing framing already covers it.
- If JLCPCB assembly cost of a 4-layer board with a PHY and a MagJack turned out to exceed a
  commodity USB-Ethernet dongle, the alternative is **a USB Ethernet adapter on the host** and a
  USB-only base station. **This was priced on 2026-12-09 and the board wins**, see §10.

## 9. For future sessions

The rule: **base station = radio modem + tracker controller; Ethernet is the modem uplink to a
host, never a client LAN port.**

```bash
# the throughput facts this decision rests on
grep -n "1377\|1797\|2540" docs/rp2040/esp32-vs-rp2040-rx-analysis-2026-07-27.md \
     docs/rp2040/mcu-assessment-rp2040-vs-esp32.md
# the interface the board actually has today
/usr/bin/python3 -c "
import pcbnew;b=pcbnew.LoadBoard('docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb')
print([str(f.GetReference()) for f in b.GetFootprints() if str(f.GetReference()).startswith('J_')])"
# expect: ['J_PWR', 'J_SWD'] -- no Ethernet, no tracker interface
```

---

## 10. The Ethernet cost, priced (was open in §8)

Measured 2026-12-09 against the live JLCPCB/LCSC catalogue via
`docs/analysis/base-station-adr149/price_ethernet_adr159.py`. Stock floor 1,000 units, 1-unit price
tier (worst case for a prototype run):

| item | cheapest in-stock | price | stock | note |
|---|---|---|---|---|
| RMII PHY | **C45223** | **$0.79** | 20,654 | 10/100BASE-TX, 1.6–3.6 V, −40…+85 °C |
| RMII PHY (next) | C93024 | $0.87 | 7,432 | −0…+70 °C, tighter |
| MagJack (RJ45 + magnetics) | **C12074** | **$1.71** | 117,266 | filtered, non-PoE, 0…+70 °C |
| bare RJ45 (if discrete magnetics) | C54929959 | $0.07 | 1,350 | needs separate transformer |
| 25 MHz crystal | C117869 | $0.15 | 3,649 | PHY reference clock |

**BOM cost of the Ethernet interface: $2.50** (PHY + MagJack), or $2.65 if the PHY needs its own
crystal. Every line has ample stock, so this is buyable, not hypothetical.

**Decision: put the jack on the board.** A USB 2.0-to-Gigabit adapter is $15–25 and adds a cable, a
connector and a failure point; the board-integrated interface is **~$2.50 in parts** and removes the
host's dependency on USB Ethernet driver support in whatever kernel the field laptop happens to run.
The parts cost was the only open objection to the design, and it does not survive measurement.

**What is still open, and it is not price:** the **area**. A MagJack is roughly 16 × 21 mm, which is
**13 % of the current 62 × 40 mm board** for one connector, and the PHY adds its own footprint plus a
tight 25 MHz clock and 9 RMII tracks. The outline must be re-derived — that is layout work, not a
purchasing question, and it is the reason this ADR cannot yet say what the board's dimensions are.

**Caveat that must travel with the price:** these are LCSC catalogue prices at 1 unit, not an
assembled-board quote. JLCPCB charges an **extended-part loading fee per unique part** for parts
outside its basic library, and the MagJack almost certainly is one. That fee is per order, not per
board, so it is negligible at any quantity above a handful — but it is a real line and the first
order will show it.
