# ADR-164 — No onboard cellular modem yet; the host uplink is the missing piece

- **Status:** accepted (operator accepted the recommendation, 2026-12-16)
- **Date:** 2026-12-16
- **Relates:** ADR-159 (base station is a radio modem; Ethernet is the host uplink),
  ADR-158 (regulator is fixed 5 V TPS62163), `docs/BASE-STATION-PCBA-D14-FREEZE.md`
  (5 V rail budget 0.5 A cont / 1 A peak)
- **Evidence:** `docs/analysis/bs-lte-modem-recommendation.md` (measurements and
  datasheet citations), branch `pr/bs-lte-modem-recommendation`

---

## 1. Question

Operator: "Do we already have something like this on the balloon base station? If not,
why not? what would it take to add it? Which parts do you recommend and why?"

## 2. Facts found

1. **No cellular design has ever existed.** `base_station_v2.net` is 25 components:
   ESP32-S3, two LoRa2021, TPS62163 5 V buck, two AP2112K 3.3 V LDOs. Grep for
   `SIM7600|LTE|BG95|EC200` = 0. `SIM7600` appears only in diagram/gallery text —
   the old caption "LTE Cat 4 via SIM7600E-H" described a board that was never drawn.
2. **The old "no modem" reasoning is void.** `docs/analysis/telco-backhaul-gap-analysis.md`
   rejected cellular as "too big — categorically" because every cellular option was
   assumed to be a host-attached USB peripheral needing a host CPU and OS. A **UART
   AT-command modem needs neither**, so that argument does not apply to this proposal.
3. **Power is the binding constraint** (D14 freeze 5 V rail: TPS62163 1 A out, 316 mA
   design, 0.5 A cont / 1 A peak):

   | module | VBAT | TX peak | 5 V equiv @90 % | total |
   |---|---:|---:|---:|---:|
   | EC200U (Cat 1) | 3.8 V | 1.8 A typ / 2.0 A max | 1.69 A | 2.00 A |
   | BG95-M3/M5 (with GSM) | 3.8 V | 1.8 A typ / 2.7 A max | 2.28 A | 2.60 A |
   | BG95-M1/M2/M6/M9 (no GSM) | 3.3–3.8 V | 1.0 A max | 0.73 A | 1.05 A |

   All exceed the 1 A buck before base load. Riding 1 ms at 0.3 V droop needs ~2.7 mF
   bulk, and only if the buck tolerates the average.
4. **Topology is the second constraint.** An onboard modem terminates on the S3, which
   ADR-159 §5 records has **no Ethernet MAC**. The Pi's second Ethernet port has
   nothing to plug into today.
5. **Not a certification shortcut.** A CE/RED module is not a certified assembly; the
   end product still needs its own RED assessment.
6. `MCU_TX`/`MCU_RX` on the service header `J_SWD` are single-node nets — no MCU pin.

## 3. Decision

1. **Do not add a cellular modem to the base-station board yet.** The board is unfrozen,
   so it is the cheap moment — but the missing piece is the **host uplink**, not the
   modem. Adding the modem first builds the second half of a bridge whose first half is
   absent.
2. **If a cellular WAN is wanted now**, use an external LTE router on the Banana Pi
   (bench: Teltonika RUT241; mast: MikroTik LHG). It plugs into the Pi, owns its own OS
   and watchdog, and changes nothing on the board.
3. **If the modem must be onboard**, the part is **BG95-M1/M2** — the only variant whose
   TX burst fits a plausible dedicated rail (3.3 V, ≥1 A), with 0.3–0.6 Mbps below the
   ~1.4 Mbps balloon link so no rate is wasted. **Not EC200U** (Cat 1 is ~7× the balloon
   ceiling and needs 2 A at 3.8 V). **Not a GSM-capable BG95** (2.7 A peaks buy nothing).
   With it: dedicated 3.3 V ≥1 A buck from `VIN_GS` (9–18 V), a P-channel load switch
   for remote power-cycle, SIM socket, and a resolved host-uplink decision.
4. **Order of work:** host-uplink decision (ADR-159 §5: external MAC+PHY vs USB CDC to
   the Pi vs S3-as-only-IP-host) is blocking and comes first.

## 4. What this does not decide

- No part is selected, no pin allocated, no BOM or purchase.
- No schematic or PCB edit; `base_station_v2.net` unchanged.
- Certification (RED / EN 301 489) is surfaced as an operator/legal question, not decided.
- The `J_SWD` single-node UART nets are recorded as a defect to fix separately.

## 5. Numbering defect observed while filing this ADR

`scripts/adr_next_number.py` returned **092**, which is already used by
`092-wing-joint-notch-1p2mm-tab-0p8mm.md` on the unmerged branch
`pr/board-mass-audit`. The script scans only the working tree and fills the
lowest gap at or above 044, so it can hand out a number that is live on another
branch. In-flight numbers at the time were 162 and 163 (`pr/flight-two-radio-source`,
`pr/v11-mono-nonretrig`); this ADR therefore takes **164**. The script is not
changed here; the defect is recorded so the next allocation is not silently
colliding.
