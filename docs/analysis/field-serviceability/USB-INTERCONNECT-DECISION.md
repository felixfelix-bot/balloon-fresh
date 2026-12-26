# FS2/FS4: USB interconnect decision for the removable S3 carrier

Status: FS2/FS4 USB — **OPEN**. No option below may enter FS3 placement or FS4
routing until its bench rows close. This is an evidence-only record: no part is
selected, placed or routed, nothing is mated or measured, no SI value is invented.
Date: 2026-12-26. Scope: how the ESP32-S3's native USB pair (`USB_DP`/`USB_DN`)
crosses the service boundary of a field-swappable S3 carrier.

Every figure is tagged **CONFIRMED** (read from the cited source), **NOT PUBLISHED**
(the cited document does not state it), **NOT TESTED** (nobody has measured it), or
**NOT RE-VERIFIED** (a claim that exists in-repo but whose primary source this
milestone did not re-open).

## 1. What the S3's USB actually is — the load the channel must carry

- **ESP32-S3 USB is Full-Speed USB 2.0 OTG (12 Mbps), with an integrated
  transceiver, and no High-Speed (480 Mbps) capability.** CONFIRMED — Espressif
  ESP32-S3 datasheet text held in-repo
  (`docs/analysis/base-station-power-budget/vendor/esp32s3.txt`): "full-speed USB
  2.0 On-The-Go (OTG) interface" (l. 952); §5.2.1.7 "USB 2.0 OTG Full-Speed
  Interface" (l. 244, 1253–1256); block diagram "full-speed USB 2.0 OTG, USB
  Serial/JTAG" (l. 40). There is no 480 Mbps mode to qualify.
- **The uplink payload is far below even Full-Speed.** ADR-166 (accepted
  2026-12-18) selects the USB CDC-NCM gadget on the S3's native USB and records the
  balloon link as ~1.4 Mbps against 12 Mbps Full-Speed. CONFIRMED — `docs/adr/166-host-uplink-usb-cdc-ncm-first.md`
  Option B.
- **Today the pair is dangling.** `USB_DN`/`USB_DP` are single-node nets on
  `U_MCU` pads 13/14 in `base_station_v2.net` (nets 29/30). There is no USB
  connector and no ESD/return-path topology. CONFIRMED — netlist inspection and
  ADR-166 §2 ("allocated, dangling"). The service header `J_SWD` is UART0 only
  (`MCU_TX`/`MCU_RX` are single-node); it carries no USB. CONFIRMED — generator
  `gen_base_station_netlist_v2.py`.

Consequence that shapes every option: **the channel must carry a 12 Mbps
Full-Speed link, not 480 Mbps.** A High-Speed disqualifier is therefore not
automatically a Full-Speed disqualifier — but neither is Full-Speed proven by a
High-Speed-band test.

## 2. The verified Harwin HT019 finding — and its two limits

Source: Harwin **HT019** test report, "Frequency Testing in accordance with
EIA-364-108-2000 (2007) on Datamate (M80 series)", report id HT01902, Issue 2,
dated 01/12/2022,
<https://content.harwin.com/asset/7eba5ce4-9207-4d1c-aaec-a201fdacb522/HT019-Test-Report-HT019-Datamate-Frequency-Testing-to-EIA-364-108-2000-2007-USB2-0.pdf>
(fetched 2026-12-26).

| Field | Value | Status |
|---|---|---|
| Parts tested | `M80-8671005` (male **L-Tek Latched** PC-tail) + `M80-8871005` (female **L-Tek** PC-tail) | CONFIRMED (HT019 §2.1) |
| Differential impedance | chart spans **104.5–110 Ω** (≈105 Ω) against the USB **90 Ω** reference | CONFIRMED (HT019 §2.2.1) |
| Return loss / reflection / VSWR | computed against the USB 90 Ω reference, 5 mating pairs | CONFIRMED (HT019 §2.2.2–2.2.4) |
| Insertion loss | **−3 dB point between 1750 and 1800 MHz** | CONFIRMED (HT019 §2.2.5) |
| Characterised band | impedance 50 MHz–1 GHz; insertion loss 50 MHz–2 GHz | CONFIRMED (HT019 §2.2) |
| Harwin's own conclusion | "very good frequency performance for a board-mounted connector, and are very close to meeting the requirements of USB2.0" | CONFIRMED (HT019 §1.2) |
| "independent test house: marginally outside the spec for USB 2.0" | recorded in-repo at `docs/analysis/ORDER-READINESS-AUDIT.md` §5, **not located in HT019 as fetched** | **NOT RE-VERIFIED** |
| Result is for the selected J-Tek pair? | **No** — tested parts are L-Tek latched; HT019 says results are "representative of the Datamate range", a family statement | CONFIRMED (HT019 §1.2) |

**Limit 1 — wrong part.** HT019 measures an L-Tek latched pair. FS1 selected the
**J-Tek jackscrew** pair (`M80-5101642`/`M80-4001642`). The tested part is not the
selected part; only a family-level "representative" claim bridges them.

**Limit 2 — off-band for the actual link.** The report characterises the connector
only from **50 MHz upward**. USB Full-Speed signalling is centred near 12 MHz with
its low harmonics well below 50 MHz, so **HT019 does not characterise the band the
S3's link occupies at all.** Its −3 dB@1750–1800 MHz finding speaks to High-Speed
(480 Mbps), which the S3 does not have. HT019 therefore **cannot be used either to
qualify or to disqualify Full-Speed USB** through this family. It is evidence about
a band we do not use, on a part we did not select.

## 3. Fail-closed requirements matrix

Rows are claims a design decision would rest on. A row that is not CONFIRMED
blocks FS3 placement and FS4 routing. "Bench eye" = an actual enumeration/traffic
and eye/return-loss measurement on the assembled channel.

| # | Claim the design would need | Basis available now | Status | Closes with |
|---|---|---|---|---|
| U1 | S3 USB is Full-Speed-only (no HS mode) | Espressif datasheet (in-repo) | **CONFIRMED** | — |
| U2 | HS (480 Mbps) through the J-Tek pair is not qualified | HT019 −3 dB@1750–1800 MHz + 105 Ω; moot because S3 has no HS | **CONFIRMED** | — |
| U3 | Full-Speed USB operates through the J-Tek pair | HT019 is off-band (≥50 MHz); no FS-band data | **NOT TESTED** | bench FS enumeration + traffic |
| U4 | 105 Ω-vs-90 Ω mismatch does not degrade the Full-Speed eye | no FS-band measurement exists | **NOT TESTED** | bench FS eye / BER |
| U5 | The measured L-Tek result transfers to the selected J-Tek pair | family "representative" statement only | **NOT PUBLISHED** | Harwin J-Tek data or bench on the actual pair |
| U6 | Mezzanine return-path/ground supports the USB pair | no stackup review; USB currently dangling | **NOT TESTED** | stackup-specific SI review + bench |
| U7 | A dedicated USB-C/service connector delivers the Full-Speed link | no connector selected, no channel built | **NOT TESTED** | select + characterise, then bench |
| U8 | FS-only uplink meets the station requirement | ADR-166: ~1.4 Mbps payload vs 12 Mbps FS | **CONFIRMED** | — |
| U9 | The in-repo "marginally outside USB 2.0" quote is accurate | not located in HT019 as fetched | **NOT RE-VERIFIED** | re-open the primary test-house source |

No row is filled with an estimated impedance, skew, loss or margin.

## 4. Options compared (evidence only, no placement)

### Option A — Full-Speed USB across the J-Tek mezzanine (accept, FS-only)

- Removes USB from the "unknown" list by *not* needing HS: the S3 link is 12 Mbps,
  and ADR-166 already sized the payload at ~1.4 Mbps. CONFIRMED (U1, U8).
- But the only SI evidence (HT019) is off-band (U3) and on the wrong part (U5),
  so acceptance rests entirely on a bench FS enumeration + eye that has not run
  (U3, U4). Ground/return through a 17+17 signal connector is a new variable (U6).
- Cost: no extra part; USB stays inside the service mezzanine, so the service
  boundary and the data channel are the same interface.

### Option B — Dedicated USB-C/service connector, bypassing the mezzanine

- Takes `USB_DP`/`USB_DN` off the J-Tek entirely and onto a standard,
  characterisable USB channel with its own ESD and return path. The service
  mezzanine then carries only power/SPI/control, and USB integrity no longer
  depends on the Datamate family at all.
- Does **not** buy High-Speed — the S3 is FS-only regardless (U1) — so the win is
  a clean, separately-characterisable channel plus an accessible recovery port, not
  more bandwidth.
- Cost: one extra connector + ESD/return topology to select and review (U7);
  still NOT TESTED until built.

### Option C — No S3 field-mezzanine (S3 solder-down; only radios swappable)

- Deletes the USB-through-connector question outright: with the S3 not removable,
  there is no mezzanine USB channel to qualify.
- But it contradicts the operator objective that the **S3 controller** is field
  swappable, and it drops S3 identity/config-restore from the service story. This
  is a scope decision for the operator, not an SI finding.

## 5. Recommended path (conditional, not a hardware decision)

**Recommend Option B as the fail-closed default, pending bench.** It is the only
option whose acceptance does not depend on the uncharacterised Datamate SI
(U3/U5) or on carrying USB through a signal mezzanine (U6): a standard USB channel
is separately characterisable and reuses the S3's inherent Full-Speed limit rather
than fighting it. It also supplies the accessible recovery/programming port the
interface spec already requires.

Conditions before it can enter FS3/FS4: (1) select a documented USB-C/service
receptacle with ESD and return-path topology; (2) run a Full-Speed enumeration +
traffic + eye/BER bench test on the assembled channel; (3) re-open the primary
source for U9. **Option A is acceptable only if** the bench FS test passes on the
*selected J-Tek pair* (U3, U4, U5 all closed). **Option C is an operator scope
call** and, if chosen, removes FS2/FS4 USB from this milestone rather than closing
it. No option is selected here; this record only states the trade and the gaps.

## 6. What this does NOT do

No part is placed, routed, ordered or mated. No SI value is derived, scaled or
remembered. No flight hardware is touched. The `USB_DP`/`USB_DN` nets remain
dangling. FS1 remains PARTIAL; FS2/FS4 USB remains OPEN and blocks FS3/FS4.

## 7. Reproduction

```sh
cd /home/c08r4d0r/worktrees/balloon-fieldstack
python3 scripts/param_ssot_check.py
python3 -m pytest tests/test_base_station_v2_lr2021.py tests/test_base_station_v2_drev.py -q
python3 -m pytest tests/test_adr_numbering.py tests/test_field_swap_carrier_gate.py -q
git diff --check
```

HT019 was fetched on 2026-12-26; the quoted strings above are copied from it. The
Espressif lines are from the in-repo datasheet text, not from memory.
