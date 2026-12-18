# ADR-165 — Preserve a cellular option on the base-station layout; do not fit it

- **Status:** accepted (operator decision, 2026-12-16)
- **Date:** 2026-12-16
- **Amends:** ADR-164 decision 1 (which deferred the modem entirely). §2-§3 of
  ADR-164 stand: no fitted modem, host uplink first, external router for mast.
- **Relates:** ADR-137 (no RF copper or antenna connector on our laminate),
  ADR-159 §5 (ESP32-S3 has no Ethernet MAC), ADR-158 (regulator is TPS62163),
  `docs/base-station/TELCO-BACKHAUL-DECISIONS.md` (the 2026-10-14 telco paper)
- **Evidence:** `docs/analysis/bs-lte-modem-recommendation.md`; datasheets cited below
- **Consult pass:** one independent pass was run through the local router. It
  **served `kimi-k3.1-pro`, not `gpt-6-astra`** (recorded: an alias is not a
  model). Its points below are marked [C] and were re-verified by me.

---

## 1. Decision

The operator asked to **put the cellular option on the v2 layout without
committing to fitting it**. So:

1. **Reserve the option only.** No module is fitted, no BOM line is committed,
   no purchase is made.
2. **Default option part: BG95-M3.** Alternate: EC200U (a *second footprint*,
   not a drop-in — see §4).
3. **Keep the external router for mast sites** (MikroTik LHG LTE; bench: Teltonika
   RUT241). The on-board modem is for the bench, first build, and sites with
   decent signal.
4. **No board is routed or fabricated**, so reserving now costs a netlist edit
   and placement; a respin later would not be free.

## 2. What the consult caught — three things that change the plan

**[C] 1. ADR-137 blocks a bare BG95 antenna.** ADR-137 says the antenna
attaches **at the radio module's own port** (U.FL or module-native coax), and
forbids RF copper and antenna connectors on our laminate. The LoRa modules have
their own coax ports; **a bare BG95 does not** — its `ANT_MAIN` is pin 60 and
`ANT_GNSS` is pin 49, both 50 Ω LGA pads. Quectel's reference design requires a
50 Ω trace (microstrip/coplanar waveguide) plus a π matching network and a U.FL
socket on our board. That is exactly what ADR-137 forbids.

*Consequence:* a bare BG95-M3 footprint on our PCB does **not** by itself
preserve a usable option. The option is preserved either as
**(a) a daughterboard that carries its own U.FL** (BG95 module on a small
purchased carrier, e.g. the UGSM219-BG95M3#UFL class of part) plugged to our
board by a header/board-to-board connector; the antenna then attaches at the
daughterboard's own port, which ADR-137 permits; or **(b) an ADR-137
amendment**, which would require the RF design the operator said he does not
want AI to do.

> **This is the one item that changes the part wording: the option is a
> MODULE-ON-CARRIER with its own coax port, not a bare LGA module.**

**[C] 2. The existing 5 V rail is already over its recommended input.**
TPS62163 recommended input is **3 V to 17 V** (abs max 20 V); `VIN_GS` is
**9–18 V** and the D14 freeze says so. 18 V is above the recommended 17 V.
This is a **pre-existing defect, independent of the modem**, and it is recorded
here rather than fixed: the dedicated modem regulator must be rated for the full
`VIN_GS` range with margin (say 24 V class), and the TPS62163 question needs its
own card.

**[C] 3. Level translation is mandatory, and the obvious UART is the wrong one.**
BG95 UART is a **1.8 V** domain (VIH 1.2–2.0 V, VOH ≥ 1.35 V); digital-pin
absolute maximum is **2.09 V**. An ESP32-S3 3.3 V output would damage it; a
3.3 V host also cannot reliably read a 1.8 V-high signal. Quectel recommends
`TXS0108EPWR`. `PWRKEY` (pin 15) and `RESET_N` (pin 17, multiplexed from
PWRKEY) are a **1.5 V** domain, VIL ≤ 0.45 V, and must never be pulled to GND
permanently; `STATUS` (pin 20) is 1.8 V. None of these may be driven directly
from a 3.3 V GPIO.
And **pads 36/37 are the ROM bootloader/console UART** (`U0RXD`/`U0TXD`,
GPIO44/GPIO43). A modem on them would fight flashing and the boot log.

## 3. Pins — measured on the v2 netlist, not guessed

Free `U_MCU` pads on `base_station_v2.net`: **10, 11, 15, 16, 26–37**.
Of those, the unusable ones are: 28/29/30 (IO35/36/37, octal-PSRAM),
16 (IO46, input-only + strapping), 15 (IO3, strapping), 26 (IO45, strapping),
27 (IO0, strapping), 36/37 (UART0 console/boot).

**Clean pair: pads 10/11 = IO17/IO18**, which are the ESP32-S3's default
**UART1** pins — `U1TXD`/`U1RXD` — not strapping, not PSRAM, not console.
Remaining safe GPIO for control: pads 31–35 (IO38–IO42; IO39–42 are JTAG,
free while JTAG runs over USB).

Minimum reserved signal set: `UART1 TX/RX` (through the level shifter),
one open-drain driver each for `PWRKEY` and `RESET_N`, and `STATUS` through a
1.8 V→3.3 V input path. RTS/CTS optional.

## 4. Why EC200U is an alternate footprint, not an option on the same pads

EC200U is 144 pins (80 LCC + 64 LGA), 28 × 31 × 2.4 mm; BG95 is 102-pad LGA,
23.6 × 19.9 × 2.2 mm. **No shared land pattern.** And Cat-1 throughput (tens of
Mbps) exceeds what UART carries: EC200U would want USB, but the S3's USB pins
(pads 13/14, `USB_DN`/`USB_DP`) are **already used**. So the EC200U alternate is
UART-only at reduced rate and with its own footprint — recorded, not chosen.

## 5. Power

- The existing 5 V rail (TPS62163, 1 A; 316 mA design load) **cannot** feed a
  modem: BG95-M3 peak is 1.8 A typ / 2.7 A max (GSM); the LTE-only parts are
  0.8 A typ / 1.0 A max. Even the lowest variant leaves no margin on a 1 A rail.
- BG95-M3 supply range is **3.3–4.3 V, nominal 3.8 V** (the M1/M2 parts are
  2.6–4.8 V, nominal 3.3 V). It is **not** a 5 V part and must not hang off
  `+5V_PCBA`.
- Quectel: LTE-only needs a rail with output current **≥ 1.0 A**; if GSM/EGPRS is
  ever enabled, the rail must **exceed 2.7 A**. The reserved regulator site must
  state which of the two it is; silence here is not a specification.
- Reserved placement must allow the datasheet's own network: one source, star
  split to `VBAT_BB` (pins 32/33, trace ≥ 0.6 mm) and `VBAT_RF` (pins 52/53,
  trace ≥ 2.7 mm), 100 µF low-ESR plus the MLCC array at each pin, and a TVS.

## 6. What is reserved now, and what can wait

Reserved now (cheap while unrouted):
- a **modem-carrier connector site** (daughterboard with its own U.FL) — not a
  bare LGA footprint, see §2.1;
- a **dedicated regulator site** fed from `VIN_GS`, rated for the full input
  range and the §5 current;
- the **level shifter** site and the UART1/control pad sites from §3;
- the **SIM** socket site (on the carrier or off-board);
- placement keep-out for the module and its bypass network.

Can wait: part selection, SIM plan, AT firmware, the mast antenna decision.

## 7. Not decided here

- No schematic, PCB, netlist, BOM or purchase. `base_station_v2.net` is unchanged.
- No pin is allocated in the netlist yet; §3 states the candidates and the
  reasons, and the actual allocation belongs to the card that edits the v2
  generator.
- The TPS62163 17 V question (§2.2) is a separate card, not fixed here.
- Certification (RED / EN 301 489) remains an operator/legal question.
- `MCU_TX`/`MCU_RX` on `J_SWD` are still single-node nets (no MCU pin) — a
  separate defect, untouched here.
