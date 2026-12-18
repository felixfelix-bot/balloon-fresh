# ADR-166 — Host uplink: USB CDC-NCM first, W5500 SPI-Ethernet as the option

- **Status:** accepted (operator accepted the recommendation, 2026-12-18)
- **Date:** 2026-12-18
- **Relates:** ADR-159 §5 (ESP32-S3 has no Ethernet MAC; Ethernet needs an external
  MAC+PHY), ADR-159 §10–11 (PHY-only cost/area estimates invalidated; MagJack
  344 mm²), ADR-164 (no onboard modem yet; the host uplink is the missing piece),
  ADR-165 (cellular option preserved)
- **Measured on:** `base_station_v2.net` (25 parts, 62 × 50 mm board of record)

---

## 1. The question

ADR-164 left one blocking decision open: **how does the base station talk to the
Banana Pi?** Three routes exist, and the earlier ADR-159 analysis priced only the
PHY (now retracted because the S3 has **no internal MAC**). This ADR compares the
three on the real constraints: pins, area, cost, firmware, and what the Pi sees.

## 2. What the board already has (measured)

- `USB_DN`/`USB_DP` are **single-node nets** on `U_MCU` pads 13/14 — allocated,
  dangling. There is no USB connector today.
- `MCU_TX`/`MCU_RX` on `J_SWD` are single-node nets (no MCU pin) — the service
  header is a UART0-only port, and UART0 is the boot/console UART.
- Free GPIO after PSRAM/strapping/console: pads 10, 11 (IO17/IO18 = UART1),
  31–35 (IO38–IO42, JTAG), 33–35 usable; SPI1/SPI2 are **taken** by the two
  LR2021s, so an SPI Ethernet controller needs a free SPI bus or SPI2 sharing.
- Board of record: 62 × 50 mm = 3,108 mm²; the two LR2021s alone are 682 mm²
  (22 %). A MagJack is ~16.0 × 21.5 = 344 mm² (11 %).

## 3. The three options

### Option A — external SPI Ethernet MAC+PHY (W5500) + MagJack

| | |
|---|---|
| part | WIZnet **W5500**, LQFP-48 7×7 mm, 3.3 V (5 V-tolerant I/O), 132 mA typ at 100 Mbps, hardwired TCP/IP + 10/100 MAC+PHY, SPI up to 80 MHz (33.3 MHz guaranteed) |
| board cost | chip + 25 MHz crystal + MagJack (344 mm²) + its own 3.3 V current + SPI pins + reset/INT |
| firmware | ESP-IDF `esp_eth` has a W5500 SPI driver; a real `eth` netif and lwIP on the S3 |
| **pro** | a real RJ45: cable to the Pi's Ethernet port, no USB host dependency, no driver on the host OS, 100 Mbps, survives the Pi rebooting its USB stack |
| **con** | **11 % of the board for the jack**, a second high-speed clock, more 3.3 V load, SPI pin pressure, and the S3 must run its own TCP/IP over the W5500 anyway |

### Option B — USB CDC-NCM gadget on the S3's native USB (pads 13/14)

| | |
|---|---|
| part | none extra — a **USB connector** on pads 13/14 (`USB_DN`/`USB_DP` already netted, currently dangling) |
| firmware | `esp_tinyusb` + TinyUSB **CDC-NCM**; Espressif ships the `tusb_ncm` example for ESP32-S3 |
| host side | Linux binds `cdc_ncm` **built in** (no driver install); the Pi sees `enx…` |
| **pro** | zero new chips, zero new clock, no SPI pins, no 344 mm² jack; the balloon link is ~1.4 Mbps against 12 Mbps full-speed USB — ample |
| **con** | the Pi must be a USB host (it is); Windows needs an NCM driver; a second cable/connector; USB is device-mode only, so the S3 can never be the host of another USB device |

### Option C — S3 is the only IP host (no Pi link)

- **pro:** nothing to add.
- **con:** contradicts ADR-159 (the Pi is the documented supported host, and
  multi-WAN bonding lives there); the tracker control loop and the bonding
  logic would move onto an MCU with no OS. **Rejected.**

## 4. Recommendation

**Option B, USB CDC-NCM**, because:

1. It is the **cheapest possible** closing of ADR-164's blocking gap: no new
   part, no new rail, no new clock — the pads are already netted and dangling.
2. It does **not** spend 11 % of a 62 × 50 mm board on a MagJack that ADR-159
   §11 already showed cannot fit without re-deriving the outline.
3. Bandwidth is not the constraint: the balloon link is ~1.4 Mbps measured;
   full-speed USB is 12 Mbps; NCM carries Ethernet frames fine at that rate.
4. The Linux host driver is built in (`cdc_ncm`), so the Pi needs no install.

**Keep Option A (W5500 + MagJack) as the documented alternative** for the case
where the uplink must be a fixed RJ45 (a mast site with no USB host, or a host
that must not run a USB network driver). It is the "Ethernet" answer ADR-159 §5
describes (external MAC+PHY) and is buildable today.

**What would change the answer:**
- If the Pi is replaced by a host with no USB port, or USB networking proves
  unreliable on the target OS → Option A.
- If the station must be a passive wired segment (no host CPU at all) → not
  these options; that is ADR-159's rejected framing.
- If board area frees up and a dedicated RJ45 is wanted for field robustness →
  Option A becomes preferred on its merits (no USB cable).

## 5. Consequences

1. `USB_DN`/`USB_DP` stop being single-node nets: the next netlist edit adds a
   USB connector there and records it.
2. Firmware: TinyUSB NCM class + lwIP netif on the S3; the Pi gets a new
   interface, usable by the bonding stack unchanged.
3. **No schematic/PCB/BOM edit in this ADR.** It decides the route; the netlist
   edit is a separate card (as with ADR-165).
4. The S3 cannot be a USB host — any future USB peripheral must not be planned
   on that port.

## 6. Not decided here

- No part, pin allocation, BOM or purchase beyond what §3 cites.
- Certification untouched.
- The TPS62163 17 V input defect and the `J_SWD` single-node nets stay separate
  cards (ADR-165 §7).
