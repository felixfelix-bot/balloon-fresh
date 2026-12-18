# Base-station cellular backhaul: is a UART modem the way, and why wasn't it there?

**Status:** recommendation, 2026-12-16. Grounded in the v2 netlist and two datasheets.
**No schematic or PCB edit.** Baseline: master `839129f0`.

## The short answer

1. **No — there is no cellular modem on the base station.** Not a missing part: there
   was never a cellular *design*. `base_station_v2.net` has 25 components: ESP32-S3 +
   two LoRa2021 + a TPS62163 5 V buck + two AP2112K 3.3 V LDOs. No LTE ref, no SIM
   socket, no UART pair. `SIM7600` appears in this repo only in diagram/description
   text (`make_system_diagram.py`, `make_board_gallery.py`), which is why the old board
   gallery caption said "LTE Cat 4 via SIM7600E-H (no 5G)" — **that caption described a
   board that was never drawn.**
2. **Why not:** the earlier gap analysis (`docs/analysis/telco-backhaul-gap-analysis.md`)
   answered "too big — categorically" on the premise *"every cellular option is a
   host-attached peripheral; this PCBA has no host CPU, no OS, no networking, no
   USB/PCIe host."*
3. **That premise is wrong for a UART modem.** A UART modem needs **no OS, no USB host,
   no networking stack on the board** — it is an AT-command serial peripheral. The
   objection was about *USB modems on an SBC*. It does not survive contact with the
   proposal.
4. **But the proposal still has two real walls, and they are not the one you'd expect:**
   **power** (measured, below) and **the host uplink** — an onboard modem terminates on
   the **S3**, and the S3 has no Ethernet MAC. It does not magically become the
   modem+router the Banana Pi expects.

## Wall 1: the 1 A buck cannot feed an LTE TX burst

Base-station rail, measured from the v2 netlist and the frozen budget:

| quantity | value | source |
|---|---:|---|
| VIN_GS input | 9–18 V | `J_PWR`, D14 freeze |
| 5 V buck | TPS62163, **1 A out** | `U_REG` in `base_station_v2.net` |
| 3.3 V LDOs | AP2112K (600 mA class), one for MCU, one for radios | `U_LDO`, `U_LR_LDO` |
| 5 V rail design total | **316 mA** | D14 freeze |
| budgeted continuous / peak | **0.5 A / 1 A** | D14 freeze |

Now the modules, from their own hardware-design PDFs (fetched 2026-12-16):

| module | VBAT | peak current | 5 V equivalent @90 % | + base 316 mA |
|---|---|---:|---:|---:|
| **EC200U** (Cat 1, LTE-only) | 3.8 V | **1.8 A typ, 2.0 A max** (`IVBAT` Table 41; "at least 2 A") | **1.69 A** | **2.00 A** |
| **BG95-M3/M5** (with GSM) | 3.8 V | **1.8 A typ, 2.7 A max** (Table 38) | **2.28 A** | **2.60 A** |
| BG95-M1/M2/M6/M9 (Cat-M1/NB2 only) | 3.3–3.8 V | **1.0 A max** (Table 38) | **0.73 A** | **1.05 A** |

**Every one of them exceeds the 1 A buck**, even the lowest-current BG95 variant, before
the base load. A 1 A TPS62163 cannot be made to deliver a 2 A burst with capacitors alone:
riding a 1 ms burst at 0.3 V droop needs **~2.7 mF** of bulk on the 5 V rail for the
BG95 case, and that is *if* the buck's real current limit tolerates the average.

**So the fix is not "a few hundred mA on the existing rail."** It is **a dedicated
converter for the modem**, fed from `VIN_GS` (9–18 V) — the same conclusion the earlier
paper reached for the *router*: feed it from `VIN_GS`, do not touch the frozen 5 V
network. That is a board change, not an addendum, because the modem lives on the board.

**Recommended supply topology if it goes on the board:** 12 V-class input → dedicated
buck to 3.8 V at **≥2.5 A** (GSM-capable module) or **≥1.5 A** (LTE-only), with the
vendor's own star routing (VBAT_BB / VBAT_RF separate, 100 µF + MLCC array at the pins,
2.7 mm VBAT_RF trace). One **P-channel load switch** so the modem can be fully
power-cycled by the MCU — this is the single most valuable line item for an unattended
site, because it is how you recover a wedged modem without a site visit.

## Wall 2: an onboard modem terminates on the S3, not on the host

ADR-159's decision stands: **the base station is a radio modem; Ethernet is the host
uplink to the Banana Pi.** But read §5 of that ADR — the ESP32-S3 has **no internal
Ethernet MAC**, and the corrected record says Ethernet needs an external MAC+PHY
(SPI-Ethernet) which is not selected and not costed.

Consequences:

- A modem on the S3's UART gives the **S3** an IP path. For that to be useful to the
  Banana Pi, the S3 must run PPP, route/NAT or bridge, and still present *something* to
  the Pi. **The Pi's second Ethernet port has nothing to plug into today.**
- So "UART modem on the board" does **not** replace "router on the Pi". It adds a second
  thing the S3 has to be responsible for, on top of the balloon link and the tracker.
- The clean version is: **the Pi keeps owning routing/NAT/bonding; the S3 owns the
  balloon link; a UART modem on the S3 is a *second backhaul* the S3 must forward** — or
  it goes on the Pi (USB/router), where the OS and the routing stack already exist.

The earlier paper's Rank 1 — an external router on the Pi — therefore still wins on
**topology**, not on the stale "no OS" argument.

## Wall 3 (smaller, but real): certification is of the finished product

A CE/RED-certified module is not a certified assembly. The end product still needs its
own RED assessment (EN 301 489 EMC, EN 62368 safety, and the radio test report can be
reused from the module only if the antenna and layout match the module's grant — a
different antenna or a badly kept-out RF section can invalidate the re-use). A
pre-certified module cuts the work; it does not remove it. For a one-off ground station
this may be acceptable without formal certification; for anything sold or operated
commercially in DE it is not optional. **This is a legal question, not an engineering
one — flag it to the operator, do not decide it here.**

## Which part, if it goes on the board

| | **EC200U** (Cat 1) | **BG95-M1/M2** (Cat-M1/NB2) | **BG95-M3** (with GSM) |
|---|---|---|---|
| rate | 10/5 Mbps | ~0.3–0.6 Mbps | same |
| peak current | 1.8 A typ / 2.0 A | **1.0 A max** | 2.7 A max |
| supply rail needed | 3.8 V @ ≥2 A | 3.3 V @ ≥1 A | 3.8 V @ ≥2.7 A |
| vs balloon link (~1.4 Mbps) | 7× headroom | **below the link — throttle** | same |
| EU availability | EC200U-EU | BG95-M2/M6 | M3 |
| fit for this station | **overkill** | **enough for control-plane/telemetry** | overkill; GSM adds power |

**My recommendation, in order:**

1. **Do not put a modem on the base-station board yet.** The board is not frozen, so
   this is the *cheap* moment — but the two walls above say the modem is not the thing
   that is missing. **The missing piece is the host uplink** (ADR-159 §5: no Ethernet
   MAC, nothing selected). Adding a modem before the Pi can talk to the board builds the
   second half of a bridge whose first half is absent.
2. **If a cellular WAN is wanted now**, the existing Rank-1 answer is unchanged and
   correct: **an external LTE router on the Banana Pi** (Teltonika RUT241 for the bench;
   MikroTik LHG LTE kit for a mast). It plugs into the Pi's second port, owns its own OS
   and watchdog, and changes nothing on the board.
3. **If the modem must be on the board** (cost, single box, no second mains adapter),
   then the part is **BG95-M1/M2** — it is the only one whose TX burst fits a plausible
   dedicated rail (3.3 V, ≥1 A), and its ~0.3–0.6 Mbps is *below* the balloon link, so no
   rate is wasted on an uplink the balloon cannot feed. **Not EC200U**: Cat 1 is 7× the
   balloon ceiling and needs 2 A at 3.8 V for no benefit. **Not a GSM-capable BG95**:
   2.7 A peaks buy nothing here.
   With it: a dedicated 3.3 V ≥1 A buck from `VIN_GS`, a load switch, SIM socket, and
   **a host-uplink decision** (external MAC+PHY, or accept that the Pi cannot read the
   modem directly).

## What it would take, concretely (no schematic exists — that is the good news)

Base station has **no schematic, no PCB, no gerber**; the v2 artefact is a netlist.
Nothing is fabricated. So the cost of deciding now is a design decision, not a respin:

1. **Decide the host uplink** (blocking): Ethernet MAC+PHY (unselected, uncosted per
   ADR-159 §5) vs USB CDC to the Pi vs accept the S3 as the only IP host.
2. **Decide modem placement**: onboard (needs the rail + load switch + SIM + antenna
   keep-out + RF coexistence) vs external router on the Pi.
3. **If onboard**: add to `gen_base_station_netlist_v2.py` — modem symbol and footprint
   from the vendor drawing, the 3.3 V ≥1 A (or 3.8 V ≥2 A) buck from `VIN_GS`, the load
   switch, SIM socket, 4-wire UART to **pads 36/37 (GPIO43/44 = U0TXD/U0RXD — free on
   v2)** plus RTS/CTS if flow control is used, and an antenna connector with a keep-out.
4. **Power budget revision**: `docs/BASE-STATION-PCBA-D14-FREEZE.md` and the
   `docs/analysis/base-station-power-budget/` figures — the modem is a *dedicated rail*
   load on `VIN_GS`, not a 5 V rail load; state both.
5. **Certification note** (RED/EN 301 489) in the ADR.
6. **Also fix while there:** `MCU_TX`/`MCU_RX` on the service header `J_SWD` currently
   reach **no MCU pin** (single-node nets — measured on `base_station_v2.net`). The
   header cannot flash or talk to the module as drawn.

## One correction to my own evidence

I asked Astra for this and the router **served `kimi-k3.1-pro`, not `gpt-6-astra`** —
recorded because an alias is not a model. Its substantive points (the stale "no OS"
objection, the topology gap, the burst-current arithmetic) I re-derived from the repo
and the datasheets above; **the numbers here are mine, not the consult's.**

## Reproduce

```bash
# no cellular part on the v2 netlist
grep -c "SIM7600\|LTE\|BG95\|EC200" tracker/hardware/base_station/base_station_v2.net   # 0
# single-node nets: the service header's UART has no MCU endpoint
/usr/bin/python3 - <<'PY'
import re
t=open('tracker/hardware/base_station/base_station_v2.net').read()
for c,n,b in re.findall(r'\(net \(code "?(\d+)"?\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)',t,re.S):
    nd=re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',b)
    if len(nd)==1 and 'MCU_' in n: print(n, nd)
PY
# free MCU pads incl. UART0 (36/37)
```
