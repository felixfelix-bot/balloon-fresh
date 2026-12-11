# LoRa2021 module pin-map evidence — bounded v2 generator repair

Inspected at repository HEAD `7ead1e2e135d3568e8ddfeea785ba806cfaef75a` (2026-12-11). No hardware, generator, gate, netlist or PCB changes were made by this evidence task. This is a pin-assignment recommendation, not fabrication or firmware qualification.

## Primary authority and reproducible evidence

1. NiceRF **LoRa2021 Module Datasheet V1.3**, §7, printed/PDF page 6: `docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf`.
   SHA-256: `6ab1befc568e1b56ab0cd701b45903f336c91af4db2ff2c723bb8b5f1b75b6c3`.
   Vendor source URL recorded in the asset index: <https://www.nicerf.com/upload/20260410/854dad89545deb389f58e7f6a38971f4.pdf>. This task inspected the repository PDF, not a fresh download.
2. Semtech **LR2021/LR2022/LR2012 Final Datasheet Rev. 2.2**, `docs/lr2021-research/semtech-official/LR2021_LR2022_LR2012_Datasheet_v2.2.pdf`: §1.9.3 p34 (TCXO connection and regulator); Table 2-1 p35 (chip pins, not module pads); §6.8.1 p123 and §6.8.3 p124 (DIO function/IRQ routing); §6.11.3 p131 (TCXO control). These sections were independently extracted from the PDF with `pdftotext -layout`, not inferred from generator constants or repository prose.
3. [Source-labelled full page PNG](vendor-LoRa2021-V1.3-page6.png): direct page-6 raster retaining the NiceRF logo, Rev 1.3 and printed page number. Created with:

   ```sh
   pdftoppm -f 6 -l 6 -scale-to 1800 -png -singlefile \
     docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf \
     docs/analysis/base-v2-pinmap-fix/vendor-LoRa2021-V1.3-page6
   pdftotext -f 6 -l 6 -layout docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf -
   ```

The raster was visually checked: table and underside pad labels agree; **13 is VTCXO, O**. Shield-side and underside photographs are mirrored views, not different pad maps. Shield-side bottom edge runs 1…9 left-to-right, top edge 18…10. Do not copy underside left-to-right ordering into a top-view footprint.

## Complete vendor semantics and recommended v2 assignments

`I` and `O` are relative to the **module**. A dash means the vendor I/O cell is blank, not that the pad is NC. `NC` below means deliberately no carrier net/node, not a common net named NC.

| Module pad | Vendor function | Vendor I/O | U_LR1 recommended net | U_LR2 recommended net |
|---:|---|:---:|---|---|
| 1 | VCC: positive supply | — | +3V3_LR | +3V3_LR |
| 2 | GND | — | GND | GND |
| 3 | MISO: SPI data output | O | SPI1_MISO | SPI2_MISO |
| 4 | MOSI: SPI data input | I | SPI1_MOSI | SPI2_MOSI |
| 5 | SCK: SPI clock input | I | SPI1_SCK | SPI2_SCK |
| 6 | NSS: SPI chip-select input | I | LR1_CS_N | LR2_CS_N |
| 7 | BUSY: status output | O | LR1_BUSY | LR2_BUSY |
| 8 | GND | — | GND | GND |
| 9 | ANT: sub-GHz, external 50-ohm antenna | — | NC on carrier | NC on carrier |
| 10 | 2.4/S_ANT: 2.4 GHz/S-band, external 50-ohm antenna | — | NC on carrier | NC on carrier |
| 11 | GND | — | GND | GND |
| 12 | GND | — | GND | GND |
| 13 | VTCXO: supplies external TCXO | O | NC | NC |
| 14 | RST: reset-trigger input | I | LR1_RESET_N | LR2_RESET_N |
| 15 | DIO9: multipurpose digital interface | IO | LR1_IRQ | LR2_IRQ |
| 16 | DIO8: multipurpose digital interface | IO | NC | NC |
| 17 | DIO7: multipurpose digital interface | IO | NC | NC |
| 18 | GND | — | GND | GND |

Thus each radio has **13 assigned pads**, with the exact omitted set **{9,10,13,16,17}**. All five grounds **{2,8,11,12,18}** must be present. The net names above preserve the v2 design's separate buses and radio rail; these names are project policy, whereas the pad functions are independently vendor-sourced.

### VTCXO direction and control: not a host GPIO or supply input

NiceRF §7 explicitly says **O — “Can provide power for an external TCXO.”** Consequently pad 13 must not be tied to +3V3_LR, +3V3_MCU, ground, reset, IRQ, or a putative host TCXO-enable GPIO.

Semtech §1.9.3 states that an external TCXO's clock connects to **XTA**, XTB is unconnected, and its supply can come from the internal regulator through VTCXO, programmed using **SetTcxoMode**. §6.11.3 specifies opcode **0x0120**, operation in **Standby RC**, programmable typical supply voltages **1.6/1.7/1.8/2.2/2.4/2.7/3.0/3.3 V**, and oscillator startup time in 32 MHz periods. Returning to normal XOSC operation after TCXO mode requires a complete chip reset. This is SPI-controlled internal power functionality, not a separate MCU enable signal.

The module's complete 18-pad table exposes neither XTA/XTB nor the chip's NTC sense input. VTCXO alone therefore does not establish a usable external-reference or NTC-compensation interface on the carrier. Do not confuse **module pad 3 = MISO** with **chip pin 3 = NTC**, or **module pad 13 = VTCXO** with chip pin 13.

**Unresolved variant caveat:** the vendor module electrical table lists crystal and TCXO frequency-error cases; it does not prove which reference is populated in every purchased unit. `docs/assets/lr2021/README.md:18,48–58` claims an onboard TCXO and detailed switching behaviour; those claims are not established by module §7 and conflict with the plain-crystal module account in ADR-059 / `docs/LR2021-LESSONS-2026-09.md`. Do not enable TCXO mode merely because a pad is named VTCXO. Actual module BOM and firmware oscillator configuration remain a separate verification obligation. No fixed output voltage or unconditional TX/RX/sleep behaviour is assumed by this map.

### DIO9 IRQ and DIO7/DIO8 NC are design choices, not vendor NC pins

NiceRF identifies all three as **multipurpose IO**, not mandatory IRQ or unused pins. Semtech §6.8.1 supports DIO5…11 configuration including NONE (Hi-Z), IRQ output, RF-switch output and other functions; §6.8.3 maps selected IRQs to a chosen DIO configured as IRQ. DIO9 is therefore a valid selected IRQ endpoint, **not an immutable chip IRQ pin**. Firmware must configure DIO9 and its IRQ mask to match pad 15 wiring. DIO7 and DIO8 can remain physically unconnected for this chosen interface; unused functions should be configured consistently (NONE/Hi-Z where applicable), not arbitrarily grounded. Repository usage agrees at `docs/rp2040/rp2040-wiring-guide.md:39–41` and `docs/assets/lr2021/README.md:69–75`; these are corroboration, not vendor authority.

### Antenna pads

9 and 10 are real RF ports, **not electrical NC pins**. Their omission here preserves the existing carrier policy stated in v2 (antenna attaches at the module; no carrier RF routing, ADR-137), not a claim that the radios need no antenna. RF connection, impedance, isolation, antenna/band selection and suitability for simultaneous operation are outside this bounded pin-map gate.

## Independent inspection of ADR-149-era PCB: useful but NOT a complete golden oracle

Loaded the actual PCB with distro KiCad 9.0.9 `pcbnew.LoadBoard`, then enumerated `GetFootprints()` / `Pads()` / `GetNumber()` / `GetNetname()`. No generator was run or imported.

File: `docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb`

SHA-256: `a4b03357332736bb4a7f21e308fbe04743814329f80b9eb11820871089389042`.

Both footprints are `LoRa2021_Castellated`. The extracted map, with `n=1` for U_LR1 and `n=2` for U_LR2, is:

```text
1 +3V3_MCU          2 GND              3 SPI_MISO
4 SPI_MOSI          5 SPI_SCK          6 LRn_NSS
7 LRn_BUSY          8 GND              9 LRn_ANT_SUBGHZ
10 LRn_ANT_2G4     11 GND             12 GND
13 +3V3_MCU        14 LRn_RST         15 LRn_DIO9
16 LRn_DIO8        17 LRn_DIO7        18 GND
```

**Critical qualification:** this PCB corroborates the correct SPI/control/ground pad numbering, but **both pad-13 VTCXO outputs are assigned to +3V3_MCU**. That is incompatible with treating VTCXO as an internally regulated output and must NOT be copied into v2. The PCB also names DIO7/8 and antenna nets, while v2 deliberately omits those carrier connections. A named net proves assignment, not a usable endpoint or routed continuity.

The board's MCU is an RP2040; its SPI bus is shared. It is not the S3 v2 target. ADR-149 itself records the control-board rescope, not the full current two-radio S3 map; its original purchased SX1276 choice is subsequently superseded by ADR-153 as described in v2. Therefore do not silently bless all legacy PCB assignments on the basis of its directory name.

## Boundary of the recommended gate

Check both radios against the full independent pad-function oracle above, including missing grounds, extra/duplicate assignments and the explicit omitted set. Check pad 15 to the existing per-radio IRQ net; do not invent a TCXO host-control endpoint. The old v2 assignment at this HEAD placed MISO pad 3 on ground and BUSY/reset/IRQ on ground-function pads elsewhere; it is not a harmless net-name mismatch.

This evidence does not establish footprint geometry, schematic/PCB parity, S3 pad suitability, firmware behaviour, routed connectivity, DRC, power budget, RF performance or fab readiness. No hardware was touched. No redesign is proposed.
