# ADR-159 — The base station is a radio modem, not a network switch; Ethernet is the host uplink

- **Status:** accepted (architecture); interface selection **blocked on the LR2021 second-transceiver
  layout** (ADR-153) and on the ESP32-S3 re-layout (ADR-155)
- **Correction (2026-12-10):** §5 retracts the internal-MAC/RMII premise and marks
  dependent Ethernet pin, area, BOM and capacity claims for revalidation.
- **Date:** 2026-12-09
- **Relates:** ADR-155 (ESP32-S3), ADR-156 (one MCU on the combined board), ADR-153 (two LR2021 for
  full duplex), ADR-137 (no RF on our laminate), ADR-150 (inflator + radio on one board)

---

> **Correction 2026-12-10:** the final dated amendment retracts speed-mismatch
> arguments against bridging/Internet and unconditional bonding/rate predictions.
> The modem/tracker versus host separation survives.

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

### Factual correction (2026-12-10; clarifies, does not replace the architecture decision)

**The ESP32-S3 has no integrated Ethernet MAC.** Espressif's
[ESP32-S3 ESP-IDF documentation, MAC Address section](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/system/misc_system_api.html#mac-address)
states: "Although ESP32-S3 has no integrated Ethernet MAC", an Ethernet MAC address
can be used with "an external ethernet interface such as an SPI-Ethernet device".
A MAC *address* does not imply a hardware MAC peripheral.

The earlier internal-MAC/native-RMII premise below is **retracted**. A bare RMII PHY
is insufficient: Ethernet on this MCU requires external MAC and PHY functionality,
for example an external SPI Ethernet MAC+PHY controller. This correction selects no
part, allocates no pins, and establishes no throughput or latency result.

The **radio-modem + tracker controller / Ethernet host-uplink decision stands**.
The following dependent claims elsewhere in this ADR require revalidation:

- **§3 and §6:** the diagram's `ESP32-S3 + PHY` omits the external MAC. The 100 Mbps
  seam, utilisation/headroom and "control plane is free" statements are not measured
  end-to-end capacity of an ESP32-S3/external-controller implementation.
- **§5, §7 and §8:** the nine RMII signals, PHY-only clocking and component/area budget are
  not a valid ESP32-S3 interface design. Revalidate the host-bus/pin budget, clocking,
  firmware integration and complete MAC+PHY BOM; do not allocate from the old list.
- **§8 and §10:** the $2.50/$2.65 PHY-plus-jack estimate omits the external MAC. It is
  not a complete ESP32-S3 Ethernet BOM, and the price comparison does not establish
  that the integrated board wins. Component selection and costing remain open.
- **§10–§12:** the PHY-only footprint/clock/RMII routing assumptions, 852 mm2 addition
  total, packing floor and candidate outlines require revalidation with the complete
  interface. Existing-board measurements remain historical measurements, not proof
  that the corrected Ethernet design fits. References to an interface-board "PHY"
  must include external MAC functionality; no PCB or board split is changed here.

### Historical premise and estimates — invalidated by the correction above

The following original text is retained as decision history, **not implementation
guidance**; its internal-MAC claim and dependent estimates must not be used:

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

> **Historical incomplete BOM:** the §5 correction supersedes the PHY-only cost
> conclusion below; external MAC+PHY selection and pricing require revalidation.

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

---

## 11. The outline, derived (was open in §10)

> **Historical interface-area estimate:** the §5 correction invalidates the
> PHY-only addition budget and dependent packing/outline estimates below.

Measured 2026-12-09 on the **current** board of record,
`docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb` (the ADR-153
two-LR2021 layout), by `docs/analysis/base-station-adr149/derive_outline_adr159.py`:

| quantity | measured |
|---|---|
| outline | **62.1 x 50.0 mm = 3,108 mm2** |
| parts | 26 |
| courtyard sum | **1,111 mm2 = 36 %** of the outline |
| two LR2021s (`U_LR1`, `U_LR2`) | 21.8 x 15.6 mm each = **682 mm2 = 22 %** on their own |

**The board is not full, and it is not uniformly empty either.** Band occupancy across the
62 mm width:

| band | occupied |
|---|---|
| y 0–5 | 25 % |
| y 5–10 | 14 % |
| y 10–15 | 15 % |
| y 15–20 | **7 %** |
| y 20–25 | 40 % |
| y 25–40 | the two LR2021s, packed edge to edge |

So the **radio block is genuinely tight** — the two modules sit side by side and consume their band
almost completely — while the **25 mm strip above them is 7–25 % occupied**.

### What the ADR-159 additions cost in area

| addition | courtyard |
|---|---|
| MagJack C12074 (RJ45 with magnetics) | **16.0 x 21.5 = 344 mm2** |
| tracker stepper drivers (2x A4988-class) | 20.0 x 16.0 = 320 mm2 |
| tracker connector (2x10) | 26.0 x 6.0 = 156 mm2 |
| PHY (C45223) + 25 MHz crystal + straps | 32 mm2 |
| **total** | **852 mm2** |

### The answer, and it is a floor

Shelved packing of all 26 existing courtyards plus the six additions gives the smallest rectangle
**47.0 x 75.2 mm = 3,536 mm2 — 14 % larger than today**, and **reoriented** (tall rather than wide),
because two MagJacks-class connectors and a stepper block do not tile into a 62 x 50 landscape.

**That number is a floor, not a placement.** It excludes, deliberately and explicitly: RF keepout
between the two LR2021s, antenna clearance, connector edge access, the buck converter's switching
loop, mounting holes, and the tracker's mechanical envelope. **The real board will be larger.**

### The decision this supports

**Do not try to hold 62 x 50 mm.** Three shapes are available, and the choice is a layout question
that needs the tracker mechanics resolved first:

1. **One board, ~60 x 80 mm.** Simplest assembly, one stencil, one order. Costs area and puts the
   stepper drivers — the noisiest thing on the board — next to the radios.
2. **Two boards: radio head + interface board.** The radio head keeps the tight 62 x 50 with the two
   LR2021s and the buck; the interface board carries PHY, MagJack, tracker drivers and the connectors,
   connected by a short ribbon or board-to-board header. **This is preferred**: it keeps the RF section
   small and quiet, and it is the same split the ADR already describes logically (modem vs host).
3. **Radio head + host does the tracker.** If the Banana Pi drives the steppers over USB/serial, the
   board loses 476 mm2 of the 852 and stays near 62 x 50. Rejected: it puts a hard real-time control
   loop on a Linux host and re-introduces the PC dependency the design is trying to remove.

**Recommendation: shape 2.** It is the only one that both keeps the RF block compact and removes the
host dependency for pointing. It also means the radio head is orderable *before* the tracker work is
finished, which is the shortest path to something in the air.

**Not yet decided, and it cannot be until the tracker mechanics are chosen:** the board-to-board
connector and whether the interface board is the same outline as the head.

---

## 12. Regulator fix applied to the dual-LR2021 board, with one measured residue

ADR-158 fixed `U_REG` on `base_station_routed_final.kicad_pcb` only. The **current** board of record
carried the same defect, so it was fixed here too:

- `U_REG` `TPS62162` (fixed **3.3 V**) -> `TPS62163DSGR` (fixed **5 V**)
- `R_FB1` 100k / `R_FB2` 22.6k removed; `REG_FB` (pad 4) tied to **GND**
- 7 orphaned track stubs and 1 orphaned via swept
- on clean re-application from master, **5 further orphaned objects** went with the divider

**Measured DRC, before -> after (same board, same tool):**

| check | master | after |
|---|---|---|
| `track_dangling` | **2** | 1 |
| `unconnected_items` | 0 | **1** |
| `silk_overlap` | 10 | **8** |
| `copper_edge_clearance` | 11 | 11 |
| `silk_over_copper` / `silk_edge_clearance` / `lib_footprint_issues` | 4 / 4 / 3 | 4 / 4 / 3 |

### The one residue, stated precisely

`U_REG` pad 4 is **correctly on GND** (verified: `pad4 net = GND`) but has **no copper reaching the
GND rail**. DRC reports one `unconnected_items` between pad 4 and the GND track at
`(38.303, 19.153)`.

**Why it cannot be closed by a track or a pour:**

- U_REG is WSON-8 with pads at x=38.395 (left column) and x=40.295 (right column), y stepped every
  **0.5 mm**: pad 2 GND @ 19.245, pad 3 **REG_SW** @ 18.745, pad 4 GND @ 18.245.
- **`REG_SW` is sandwiched between the two GND pads.** Any direct link crosses the switch node.
- An attempted 2-segment bridge at 0.20 mm produced **2 `clearance` + 1 `tracks_crossing`** —
  measured, then reverted.
- A GND pour on F.Cu and B.Cu (0.5 mm clearance, thermal spokes) **also failed to reach it**:
  the pour cannot fit between pads on a 0.5 mm pitch. Measured, then reverted.

**The correct fix is a via fanout from pad 4 to an inner GND plane** — the same defect class already
recorded for `U_MCU`'s GND pads, where a per-pad legal-site search found no site at 0.4 mm pitch.
This board has **no inner ground plane** and no room at 0.5 mm pitch.

**This is a layout defect in the WSON-8 land pattern, not a routing problem.** The footprint's pad
column ordering places the switching node between two same-net pads. Recorded here rather than
papered over: the board is **not** in a state to be ordered, and the honest count is one unconnected
net plus the pre-existing silk and edge-clearance classes.

### What this changes about the recommendation in §11

Nothing. Shape 2 (**radio head + interface board**) is now *more* clearly right: the radio head keeps
the two LR2021s, the buck and this fanout problem, at a size where a proper inner GND plane fits;
the interface board carries the PHY, MagJack and tracker drivers without competing for that plane.

---

## 13. Correction: the residue is closed, and one earlier claim was wrong

§12 recorded an unreachable `U_REG` pad 4 and said *"this board has no inner ground plane and no room
at 0.5 mm pitch"*, concluding it needed a via fanout to a plane that did not exist.

**That claim was wrong.** This board has **4 copper layers**. The error was mine: I asserted "no inner
plane" from a DRC symptom instead of reading `GetCopperLayerCount()`.

Corrected measurement, and the fix:

- In1/In2 are **not** ground planes here — they carry `+3V3_MCU`, `+5V_PCBA` and `REG_PG` tracks — so
  a via fanout would still have had nowhere to land. The conclusion "no plane to fan out to" survives;
  the reasoning that reached it did not.
- **What actually blocked the route was `REG_SW`'s fanout, not the pitch.** `REG_SW` leaves pad 3
  westward to x=37.752, then runs **south to y=17.327** before turning east to its via at
  (41.084, 13.995). That vertical run walls pad 4 off from the **west**, and the diagonal walls off the
  **north**.
- Measured region occupancy (pads + tracks, all layers):
  - north of pad 4 → `REG_SW` — **blocked**
  - **east of pad 4 → EMPTY** — the only free way

**The fix is two 0.20 mm segments on B.Cu:** east from pad 4 to (39.150, 18.245), then diagonally onto
`U_REG` pad 9 — the GND thermal pad, 0.900 × 1.600 mm centred at (39.345, 18.995).

A first attempt landed at y=17.995, which **overshot past pad 9 into empty copper** and was measured as
`track_dangling`. Pad 9's bottom edge is y=18.195; the endpoint was corrected to (39.345, 18.400).

### Measured DRC, master → after

| check | master | after |
|---|---|---|
| `unconnected_items` | 0 | **0** |
| `shorting_items` | 0 | **0** |
| `clearance` | 0 | **0** |
| `tracks_crossing` | 0 | **0** |
| `track_dangling` | **2** | **1** (the pre-existing `+5V_PCBA` on In2.Cu, untouched) |
| `silk_overlap` | 10 | **8** |

**The switch node now has a real ground return and the board has one fewer defect than master.**

### The lesson, recorded because it cost three wrong attempts

Three fixes were proposed and each failed **for a different reason**, and only measurement said which:

1. a straight bridge south/west → `REG_SW` crossing (2 clearance + 1 crossing)
2. a ground pour on F.Cu/B.Cu → could not enter the 0.5 mm pad gaps
3. an east route to a GND rail at y=17.995 → **the rail was not there**; my own new copper was the only
   thing I had measured

And the framing error: **"no inner plane" was asserted from a DRC message, not from the board.** One
API call (`GetCopperLayerCount()`) would have shown 4 layers immediately.

**A residue named honestly is worth more than a residue claimed fixed — but naming it is not the same as
having diagnosed it.** The first write-up of this defect was accurate about the symptom and wrong about
the cause.

---

## 14. The radios are netted — from the vendor pin table, not from invention

ADR-153 placed both LoRa2021s with **0 of 18 pads netted** and said so honestly: *"No net assignment
to the new parts' SPI/RF pads — that is netlist work and needs the schematic."* The board therefore
could not do anything, and the RF gate could only pass it via a recorded waiver.

**The pin table was in the repository the whole time.**
`docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf` §7 documents the exact module on the board
(`LoRa2021_Castellated`, 18-pin, 19.81 × 14.98 mm, 1.29 mm pitch, 1.8–3.6 V).

### The assignment (datasheet §7, verbatim roles)

| pad | signal | net (LR1 / LR2) |
|---|---|---|
| 1 | VCC | `+3V3_MCU` |
| 2, 8, 11, 12, 18 | GND | `GND` |
| 3 | MISO | `SPI_MISO` (shared) |
| 4 | MOSI | `SPI_MOSI` (shared) |
| 5 | SCK | `SPI_SCK` (shared) |
| 6 | NSS | `LR1_NSS` / `LR2_NSS` |
| 7 | BUSY | `LR1_BUSY` / `LR2_BUSY` |
| 9 | ANTA (sub-GHz) | `LR1_ANT_SUBGHZ` / `LR2_ANT_SUBGHZ` |
| 10 | ANT 2.4/S_ANTA | `LR1_ANT_2G4` / `LR2_ANT_2G4` |
| 13 | VTCXO | `+3V3_MCU` |
| 14 | RST | `LR1_RST` / `LR2_RST` |
| 15, 16, 17 | DIO9, DIO8, DIO7 | `LRn_DIO9/8/7` |

**Both modules now report 18 of 18 pads netted.** Every pad was verified against the datasheet table
by printing the assignment, not by trusting the script's count.

### The stale waiver is deleted

`base_station_dual_lr2021_62x50.adr137-allow` existed to record the unwired radios as an explicit
non-orderable state. With the pads netted it is **obsolete**, so it is removed: measured, the gate
still passes `RESULT: PASS` with the file gone. **A waiver that outlives its defect hides the next
one.**

`--readiness` now reports exactly one block, and it is a real one:

```
BLOCK ASSEMBLY: assembly evidence unreadable: ...radio-assembly.json
ASSEMBLY EVIDENCE: BLOCKED
CARRIER POLICY: PASS (not assembly readiness)
```

### DRC moved in the honest direction

`unconnected_items` went **1 → 17**. That is not a regression: the radios now have 17 real nets with
no copper connecting them, where before they had no nets at all. **0 of 18 netted was the worse
state** — it looked cleaner only because nothing was asked of it.

### Two more traps hit and recorded

- **A near-miss with the wrong datasheet.** The first pin table I read was
  `LoRa2021F33-2G4-datasheet-v1.1.pdf` — a **different module** (39 × 21 mm, 3.93 mm pitch, 18 pads
  with `CE`, `IRQ`, dual antennas). Netting from it would have put VCC on the wrong pad. Caught by
  measuring the footprint on the board (`1.29 mm` pitch) and matching it to the right document.
- **`FindNet()` returns a dead proxy on pcbnew 9.0.9.** The script refused with *"cannot create net
  'LR1_ANT_2G4'"* rather than silently assigning net 0 — the guard earned its keep. Nets are now
  created with `NETINFO_ITEM` and re-fetched by name.

### What is still NOT true

**Pin-1 orientation is unverified.** The footprint carries no body outline and no pin-1 marker, and
the vendor land file has none either — this was already recorded in
`F33-LANDPATTERN-VERIFICATION.md` §7.2. Pads are netted **by number**, which is correct; what is not
proven is which physical end is pin 1. **That must be confirmed against the module's own marking
before any board is ordered**, because a vertical mirror would put `VCC` where `DIO7` belongs.

The board still needs routing (17 unconnected), a via fanout for the radios' ground, assembly
evidence, and re-verification of the whole outline. **Not orderable.**

## Amendment — 2026-12-10: slow Internet is not an Ethernet impossibility

**Technical correction; no new hardware acceptance or readiness claim.** Retract
§§1–2 and §8's implication that speed mismatch makes bridging or Internet
impossible or requires ≥100 Mbps. Ethernet speed is local; an adapted L2 frame
transport can bridge unequal-rate links. The modem/tracker versus host routing
split in §§3, 6 and 9 remains the architecture choice, not a physical prohibition
on an optional host-managed L2 extension. Byte metering is also possible at L2.

The ~1.4 Mbps figure is bench RX evidence, not measured two-hop Internet goodput.
Retract §2's unsupported “few hundred kbps” ceiling and §4's unconditional bonding
benefit: shared airtime, reverse ACKs, losses, duplex isolation and scheduling
must be measured. Bonding requires independently available capacity and suitable
cooperating endpoints; it may help, do nothing or regress performance. Control
traffic is not literally free (§6). No previous radio-profile table is legal
approval; occupied bandwidth and all other applicable limits need local review.

[ADR-091](091-ordinary-internet-over-slow-radio.md) proposes routed Internet with
Ethernet edges, optional separately qualified L2 extension and explicit future
network tests. Its new service policy remains Proposed. Existing hardware
amendments, routing/assembly blockers and the modem/tracker responsibility split
are not superseded by this correction.

## Accepted requirements — 2026-12-10: initial ground station and upgrade path

**User decision; documentation only, not a component selection or build approval.**

- Start with Yagi antennas on a partly 3D-printed azimuth/elevation tracker.
  No additional external power amplifier or large dish is required initially;
  retain a later upgrade path rather than making either a prerequisite.
- Mount the radio near the antenna and use short coax. Preserve ADR-137's
  purchased-radio RF handoff: the custom carrier owns digital control, power
  and ground, not antenna feeds or coax launches.
- Ground-station size and weight are not limiting requirements. Do not retain
  an earlier compact outline as a binding constraint or apply flight mass
  constraints to this station.
- Support the small **LoRa2021** and large **LoRa2021F33-2G4** as alternative
  radio populations, **one fitted module per channel**, not both at once.
  These are distinct modules, not interchangeable pin tables or proven drop-in
  footprints. Retain the existing channel roles/count; support for alternatives
  still requires exact-variant power, control, connector, pinout and mechanical
  verification before schematic/layout changes.
- **ESP32-S3 lacks native EMAC. A PHY-only Ethernet proposal is invalid.**
  Ethernet requires external MAC and PHY functionality; §5's correction stands.
  No Ethernet controller, bus pin allocation or complete BOM is selected here.
- **Slow radio does not forbid L2 bridging.** The previous amendment stands:
  the modem/tracker versus host split is an architecture choice, while an
  optional L2 extension requires adaptation and qualification, not Ethernet-rate
  radio throughput.

This decision supersedes any reading of earlier outline/packing estimates as
mandatory ground-station limits, not the existing readiness blockers. Tracker
geometry, printed material, drives, pointing accuracy, antenna models/gain,
coax type/length/loss, power/thermal budget and later PA/dish interfaces remain
unselected or unverified. No measured geometry, link margin, throughput or
order-readiness result is asserted; validate these before selecting parts or
implementing upgrades.

## Accepted amendment — 2026-12-10: receive-first QO-100 path

**User-authorised progression; documentation only. Wiring remains PROPOSED, not
built, tested or order-ready. No purchase or transmission is authorised.** This
amendment owns the QO-100 receive-first decision and supersedes any reading of the
older Ethernet/shield discussion as requiring a second Ethernet hop or a custom
PCB for initial satellite reception. It does not replace balloon/tracker work.

### Decision and boundaries

1. Start with an **external, independent fixed dish**, compatible PLL LNB,
   protected LNB DC injector with a **DC-blocked SDR port**, IF-capable USB SDR
   and host (Banana Pi or computer). The router has **one Ethernet link to the
   host**. The host separately connects to the custom ESP32-S3/LR2021 balloon
   board and tracker; their interface selection/qualification remains open.
   The [README path diagram](../../README.md#receive-first-qo-100-and-balloon-paths)
   shows RF, DC, USB and future TX separately.
2. The receive LNB downconverts rather than transmits. For a **9.75 GHz LO**,
   the 10.4895–10.4900 GHz NB downlink becomes **739.5–740 MHz IF**. This is
   frequency arithmetic, not qualification of a selected LNB. No 10 GHz SDR or
   custom PCB is required after that downconversion. DC travels from the
   injector to the LNB along the coax, opposite received RF. Verify supply
   requirements, protection, isolation, SDR input limits, LO stability and
   polarisation/band selection before connecting anything; the SDR bias tee
   must not be assumed suitable as an LNB supply.
3. **Correct capability boundary:** LR2021 cannot directly receive 10.49 GHz.
   Downconversion can put the signal inside its tuning range, but successful
   decoding depends on modulation, bandwidth, stability and implementation;
   narrowband compatibility is **unverified**. Do not equate tuning range with
   decoding or claim that LR2021 is incapable of every narrowband mode. The
   first practical receiver is the SDR. Existing balloon LoRa/FLRC waveforms
   are not eligible QO-100 NB waveforms.
4. Keep QO-100 fixed pointing independent of the moving balloon tracker for
   simultaneous service. The earlier initial-Yagi decision remains the balloon
   path, not a requirement to receive QO-100 using that Yagi or moving mount.
5. A future TX branch would be **host -> supported TX interface -> 2.4 GHz
   filter/PA if needed -> appropriate uplink feed/dish**. It is neither approved
   nor implemented. A separately lawful, operator-permitted TX experiment
   observed via [BATC WebSDR](https://eshail.batc.org.uk/nb/) is a valid future
   experiment, not permission now. WebSDR depends on Internet access, cannot
   validate the local receiver, and must not be assumed to satisfy operational
   monitoring requirements without checking availability, latency and rules.
6. Receive-first acceptance is **not encrypted-transport or commercial-gateway
   approval**. Public low-rate coordination/discovery is technically plausible;
   the actual traffic model, automation, operator rules and licensing are
   independent gates. Consult the current [AMSAT-DL NB operating guidelines](https://amsat-dl.org/en/p4-a-nb-transponder-bandplan-and-operating-guidelines/)
   before any TX, including waveform/bandwidth, gateway/relaying restrictions
   and monitoring one's own downlink. No exemption or licence is assumed.

### Consequences and verification still required

Choose external RX first rather than delaying learning for a new PCB, attempting
direct 10 GHz reception on LR2021, or treating an unverified narrowband decoder as
the initial receiver. A demonstrated compliant decoder and qualified hardware
could justify a later alternative; tuning arithmetic alone cannot.

The [hardware delivery roadmap](../analysis/HARDWARE-DELIVERY-ROADMAP.md) remains
the implementation checklist. Its receive-only expansion is tracked separately
in [PR #802](https://github.com/felixfelix-bot/balloon-fresh/pull/802) (pending at
this amendment's authoring); this accepted decision does not assert that work is
merged or tested. Before declaring local RX working, select and document the
actual chain, verify electrical safety/DC isolation, then record beacon reception
and decoding, frequency drift, SNR, dropouts and USB capture continuity against
predeclared acceptance criteria. These hardware tests are **not run** here.

For future sessions: preserve the independent RX/balloon/TX paths and the one
router-to-host Ethernet link. Documentation checks validate links/fences and the
frequency calculation, not reception, TX permission, power safety or readiness.

### Additional acceptance boundaries

Sharing an RX/TX dish requires a purpose-designed dual-band feed, never an
ordinary splitter. LR2021 SDR operation at 2.4 GHz for a future QO-100 uplink
remains **unverified**. The NB limit is 2.7 kHz (less in some segments), not a
high-rate FLRC/FIPS transport path. Gateway/relaying outside the specifically
permitted disaster arrangements is prohibited; those arrangements require
operator and regulatory permission. Receive rules also need site-specific review.
GEO coverage is footprint-limited, not global, and stationary pointing is not
an always-on service guarantee.

The [receive-first acceptance checklist](../analysis/QO100-RECEIVE-FIRST.md)
details the outstanding RX safety, capture and host-integration evidence and
separately gated future TX. It supplements this accepted direction without
claiming hardware acceptance or replacing the delivery roadmap.
