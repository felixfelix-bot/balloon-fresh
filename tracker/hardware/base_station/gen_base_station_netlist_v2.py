#!/usr/bin/env python3
"""Generate the base-station netlist against the CURRENT decisions, not the frozen 2026-10 spec.

WHY THIS IS A REWRITE, NOT A PATCH
    The previous generator (`gen_base_station_netlist_frozen_d14.py`, preserved) traced to
    `docs/BASE-STATION-PCBA-D14-FREEZE.md`, which describes a DISCRETE ANALOGUE RF INSTRUMENT:
    an AD8318 detector, an ADL5240 VGA, two SAW filters, two bias tees, a masthead LNA feed and
    an RF switch. THREE later decisions superseded that scope and the generator followed none:

      ADR-149  the base station becomes a CONTROL BOARD; the 433 MHz front end is a purchased SPI
               module. 18 parts retire (FLT_433_A/B, U_DET, U_VGA, TEE1/2, Q_LNA_SW, C_DET1/2,
               C_VGA1/2, C_LNA1/2, C_TAP, FB_DET, FB_VGA, R_LNA_ILIM, J_LNA_FEED). Reason is
               measured, not preferential: an AD8318 needs about -55..-65 dBm while an SX1276
               demodulates at -137 dBm. ~75 dB, a factor of 30 million in power. The detector
               chain cannot be a link receiver at any price.
      ADR-153  full duplex needs TWO LR2021s, one held per direction; retires the SX1276.
      ADR-155  the ESP32-S3 module replaces the RP2040, which is retired from new designs.

    Measured 2026-12-09: the old generator still contained all 18 retired RF parts, one RP2040,
    and no LR2021 at all. It described a board nobody intends to build.

WHAT THIS EMITS
    J_PWR -> TPS62163 (fixed 5 V) -> +5V_PCBA -> AP2112K -> +3V3_MCU and +3V3_LR
    U_MCU  ESP32-S3-WROOM-1U, pads named from the module's own pad table
    U_LR1  LoRa2021_Castellated, RFI_LF 433 MHz receive
    U_LR2  LoRa2021_Castellated, RFO_HF 2450 MHz transmit
    bypass, pull-ups, service header, test points.

PAD NUMBERING AUTHORITY
    U_MCU pads come from the KiCad official footprint `ESP32-S3-WROOM-1U.kicad_mod`, cross-checked
    against `scripts/audit_esp32.py`, which encodes the module datasheet's non-negotiable pads:
        GND_PADS = {1, 40, 41}   PWR_PADS = {2}   EN_PADS = {3}   STRAP_PADS = {50, 51, 54, 55}
    A pad is named by NUMBER, never by a GPIO label: the module exposes more pads than the chip
    exposes GPIOs and the numbering differs between module revisions.

    LR2021 pads are transcribed from NiceRF `LoRa2021` Module Datasheet V1.3 §7 page 6
    (`docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf`), for the bare 18-pad cast module
    (1.29 mm pitch), NOT the near-named LoRa2021F33-2G4, whose pin table and 3.93 mm pitch differ.
    ADR-034's antenna-port identification is kept: pad 9 = ANT (sub-GHz), pad 10 = ANT-2G4.
    Pads this generator does not use are left UNCONNECTED and named in the report, never guessed.

WHAT IS DELIBERATELY NOT EMITTED
    * No RF copper. ADR-137: the antenna attaches at the module; nothing on this board routes RF.
    * No antenna connector on the carrier. ADR-137 forbids it and check_adr137_no_board_rf.py
      enforces it.
    * No Ethernet hardware: none is selected, so none is emitted.
      A placeholder would be an invented circuit.
    * No SX1280. ADR-153 D3 keeps it on the flight board.

REPRODUCE
    /usr/bin/python3 tracker/hardware/base_station/gen_base_station_netlist.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "base_station_v2.net")

COMPS = []


def add(ref, value, fp, pins):
    COMPS.append((ref, value, fp, pins))


# ================================ power entry + regulation =====================================
# TPS62163 fixed 5 V. ADR-155 listed the regulator as an open operator decision; it is settled in
# the netlist's favour (#781). The routed board carried a TPS62162, which is a FIXED 3.3 V part
# sitting on a genuinely 5 V rail, with a feedback divider that fixed parts ignore. Wrong three
# independent ways.
add("J_PWR", "VIN_GS 9-18V input",
    "TerminalBlock_4Ucon:TerminalBlock_4Ucon_1x02_P3.50mm_Vertical",
    [("1", "VIN_RAW"), ("2", "GND")])

add("U_REG", "TPS62163DSGR fixed 5V buck (3-17V in, 1A out)",
    "Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",
    # TI SLVSAM2E §6 Pin Functions, DSG package. Transcribed from the datasheet,
    # NOT counted around the package:
    #   1 PGND  2 VIN  3 EN  4 AGND  5 FB  6 VOS  7 SW  8 PG  9 EP->AGND
    # This table previously put VIN on pad 1 (PGND) and FB on pad 4 (AGND), which
    # is an input-to-ground short through the exposed pad, and moved SW and the
    # output sense onto the wrong pads. Fixed 5 V part: FB -> AGND via R_FB1.
    [("1", "GND"), ("2", "VIN_PROT"), ("3", "REG_EN"), ("4", "GND"),
     ("5", "REG_FB"), ("6", "+5V_PCBA"), ("7", "REG_SW"), ("8", "REG_PG"), ("9", "GND")])
add("R_EN", "100k VIN->EN pull-up", "Resistor_SMD:R_0402_1005Metric",
    [("1", "VIN_PROT"), ("2", "REG_EN")])
# Fixed 5 V part: the divider is GONE. REG_FB ties to GND, which is what a fixed unit expects.
add("R_FB1", "0R REG_FB->GND (fixed 5V part, divider removed)", "Resistor_SMD:R_0402_1005Metric",
    [("1", "REG_FB"), ("2", "GND")])
add("L1", "4.7uH buck inductor", "Inductor_SMD:L_Bourns-SRN4018",
    [("1", "REG_SW"), ("2", "+5V_PCBA")])
add("C_IN", "10uF 25V X7R input", "Capacitor_SMD:C_1206_3216Metric",
    [("1", "VIN_PROT"), ("2", "GND")])
add("C_OUT", "22uF 10V X7R output", "Capacitor_SMD:C_1206_3216Metric",
    [("1", "+5V_PCBA"), ("2", "GND")])
# KiCad SS34/SB120 and D_SMA: pad 1 = K, pad 2 = A.
# Series input protection conducts RAW -> PROT (A -> K); not an input-voltage clamp.
add("D_REV", "SS34 reverse protection", "Diode_SMD:D_SMA",
    [("1", "VIN_PROT"), ("2", "VIN_RAW")])
add("D_TVS", "SMBJ18A transient clamp", "Diode_SMD:D_SMB",
    [("1", "VIN_PROT"), ("2", "GND")])

# ================================ +3V3_MCU from +5V_PCBA =======================================
# Diodes DS39724 Rev2-2 pp1-3,8,12: SOT25 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT.
# Pin 4 intentionally absent (NC), never grounded.
add("U_LDO", "AP2112K-3.3TRG1 fixed 3.3V", "Package_TO_SOT_SMD:SOT-23-5",
    [("1", "+5V_PCBA"), ("2", "GND"), ("3", "+5V_PCBA"), ("5", "+3V3_MCU")])
add("C_LDO1", "2.2uF 16V X7R (effective >=1uF required)", "Capacitor_SMD:C_0805_2012Metric",
    [("1", "+3V3_MCU"), ("2", "GND")])
add("C_LDO2", "2.2uF 16V X7R (effective >=1uF required)", "Capacitor_SMD:C_0805_2012Metric",
    [("1", "+5V_PCBA"), ("2", "GND")])

# ================================ U_MCU : ESP32-S3-WROOM-1U ====================================
# ADR-155. Pad functions from the official footprint + module datasheet via audit_esp32.py.
# IO22..IO34 do not exist on the module (octal PSRAM); the internal flash pads are not broken out.
add("U_MCU", "ESP32-S3-WROOM-1U (16MB flash, 8MB octal PSRAM)",
    "RF_Module:ESP32-S3-WROOM-1U",
    [
        # ground and supply: NOT negotiable (audit_esp32.py GND_PADS / PWR_PADS)
        ("1", "GND"), ("2", "+3V3_MCU"), ("40", "GND"), ("41", "GND"),
        # EN with its RC
        ("3", "MCU_EN"),
        # native USB, no external PHY
        ("13", "USB_DN"), ("14", "USB_DP"),
        # ---- LR2021 #1 : 433 MHz RECEIVE (RFI_LF) -------------------------------------
        ("8", "SPI1_MOSI"), ("9", "SPI1_MISO"), ("22", "SPI1_SCK"),
        ("20", "LR1_CS_N"), ("19", "LR1_IRQ"), ("24", "LR1_BUSY"), ("25", "LR1_RESET_N"),
        # ---- LR2021 #2 : 2450 MHz TRANSMIT (RFO_HF) -----------------------------------
        # A SEPARATE bus on purpose. The two radios must run at the same time, and a shared SPI
        # bus would serialise them at exactly the moment duplex matters.
        ("4", "SPI2_SCK"), ("5", "SPI2_MOSI"), ("6", "SPI2_MISO"),
        ("7", "LR2_CS_N"), ("17", "LR2_IRQ"), ("12", "LR2_BUSY"), ("18", "LR2_RESET_N"),
        # ---- housekeeping ------------------------------------------------------------
        ("21", "REG_PG"),          # 5 V regulator power-good
        ("23", "PPS_IN"),          # GNSS PPS, from the host or a module not fitted here
        ("38", "I2C_SCL"), ("39", "I2C_SDA"),
    ])
add("R_MCU_EN", "10k EN pull-up", "Resistor_SMD:R_0402_1005Metric",
    [("1", "+3V3_MCU"), ("2", "MCU_EN")])
add("C_MCU_EN", "1uF EN delay", "Capacitor_SMD:C_0402_1005Metric",
    [("1", "MCU_EN"), ("2", "GND")])
# Bypass at the module. The exact count is a layout decision; this emits the documented minimum.
add("C_MCU1", "10uF bulk at module 3V3", "Capacitor_SMD:C_0805_2012Metric",
    [("1", "+3V3_MCU"), ("2", "GND")])
add("C_MCU2", "100nF local at module 3V3", "Capacitor_SMD:C_0402_1005Metric",
    [("1", "+3V3_MCU"), ("2", "GND")])

# The module has no SWD; a 4-pin service header for UART0 + EN + GND is the practical port.
add("J_SWD", "service header 1x4 (TX/RX/EN/GND)",
    "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    [("1", "+3V3_MCU"), ("2", "MCU_TX"), ("3", "GND"), ("4", "MCU_RX")])

# ================================ U_LR1 / U_LR2 : LR2021 cast =================================
# ADR-153 D1: one transceiver per direction, held there permanently.
# ADR-034: pin 9 = ANT (sub-GHz), pin 10 = ANT-2G4.
#
# The ANT pads are deliberately untouched: under ADR-137 the antenna attaches at the MODULE, so
# the correct netlist does NOT route them. What it must still do is bring SPI and control to each
# module, which is what makes it a radio rather than a decoration.
# NiceRF LoRa2021 Module Datasheet V1.3, section 7, page 6.
# DIO9 (pad 15) is the IRQ choice; firmware must configure it as such.
# VTCXO (13, output), DIO8/7 (16/17) remain open: no external TCXO/control load.
LR_COMMON = [("1", "+3V3_LR")] + [(p, "GND") for p in ("2", "8", "11", "12", "18")]
add("U_LR1", "LoRa2021_Castellated - 433 MHz receive (RFI_LF)",
    "LoRa2021:LoRa2021_Castellated",
    LR_COMMON + [
        ("3", "SPI1_MISO"), ("4", "SPI1_MOSI"), ("5", "SPI1_SCK"),
        ("6", "LR1_CS_N"), ("15", "LR1_IRQ"),
        ("7", "LR1_BUSY"), ("14", "LR1_RESET_N"),
        # pads 9/10 = ANT / ANT-2G4: left open per ADR-137
    ])
add("U_LR2", "LoRa2021_Castellated - 2450 MHz transmit (RFO_HF)",
    "LoRa2021:LoRa2021_Castellated",
    LR_COMMON + [
        ("3", "SPI2_MISO"), ("4", "SPI2_MOSI"), ("5", "SPI2_SCK"),
        ("6", "LR2_CS_N"), ("15", "LR2_IRQ"),
        ("7", "LR2_BUSY"), ("14", "LR2_RESET_N"),
    ])
# Separate radio rail so a radio fault cannot brown out the MCU.
add("U_LR_LDO", "AP2112K-3.3TRG1 radio rail", "Package_TO_SOT_SMD:SOT-23-5",
    [("1", "+5V_PCBA"), ("2", "GND"), ("3", "+5V_PCBA"), ("5", "+3V3_LR")])
add("C_LR1", "1uF at U_LR1", "Capacitor_SMD:C_0603_1608Metric",
    [("1", "+3V3_LR"), ("2", "GND")])
add("C_LR2", "1uF at U_LR2", "Capacitor_SMD:C_0603_1608Metric",
    [("1", "+3V3_LR"), ("2", "GND")])

# ================================ test points ==================================================
add("TP_5V", "+5V test point", "TestPoint:TestPoint_Pad_D1.5mm", [("1", "+5V_PCBA")])
add("TP_GND", "GND test point", "TestPoint:TestPoint_Pad_D1.5mm", [("1", "GND")])

# ================================ emit =========================================================
def q(s):
    return '"%s"' % s


lines = ['(export (version "E")\n  (design\n']
lines.append('    (source "base_station_v2")\n')
lines.append('    (tool "gen_base_station_netlist.py")\n')
lines.append("  )\n")

lines.append("  (components\n")
for ref, val, fp, pins in COMPS:
    lines.append('    (comp (ref %s)\n' % q(ref))
    lines.append('      (value %s)\n' % q(val))
    # Emit a DIRECT (footprint ...) token as well as the field. The hub's proven reader
    # (build_hub_board_v9.read_netlist) regexes the direct token and falls back to "" -- a
    # fields-only netlist silently yields an EMPTY lib_id and every part becomes unplaceable with
    # no error (measured 2026-10-14: 44/44 skipped). Both forms are kept deliberately.
    lines.append('      (footprint %s)\n' % q(fp))
    lines.append("      (fields\n")
    lines.append('        (field (name "Footprint") %s)\n' % q(fp))
    lines.append("      )\n")
    lines.append("    )\n")
lines.append("  )\n")
lines.append("  (libparts\n  )\n")
lines.append("  (libraries\n  )\n")

nets = {}
for ref, val, fp, pins in COMPS:
    for pin, net in pins:
        nets.setdefault(net, []).append((ref, pin))

lines.append("  (nets\n")
for i, net in enumerate(sorted(nets), 1):
    lines.append('    (net (code "%d") (name %s)\n' % (i, q(net)))
    for ref, pin in sorted(nets[net]):
        lines.append('      (node (ref %s) (pin %s))\n' % (q(ref), q(pin)))
    lines.append("    )\n")
lines.append("  )\n")
lines.append(")\n")

open(OUT, "w").write("".join(lines))

# ================================ report ========================================================
RETIRED = ["FLT_433_A", "FLT_433_B", "U_DET", "U_VGA", "TEE1", "TEE2", "Q_LNA_SW",
           "C_DET1", "C_DET2", "C_VGA1", "C_VGA2", "C_LNA1", "C_LNA2", "C_TAP",
           "FB_DET", "FB_VGA", "R_LNA_ILIM", "J_LNA_FEED"]
present = {c[0] for c in COMPS}

print("wrote %s" % OUT)
print("  components : %d" % len(COMPS))
print("  nets       : %d" % len(nets))
print()
still = [r for r in RETIRED if r in present]
print("ADR-149 retired parts still present (must be 0 of 18): %d %s"
      % (len(still), still if still else ""))
print()
print("MCU / radio / regulator:")
for ref in ("U_MCU", "U_LR1", "U_LR2", "U_REG"):
    comp = [c for c in COMPS if c[0] == ref]
    print("  %-8s %s" % (ref, comp[0][1][:52] if comp else "MISSING"))
print()
print("rails:")
for r in ("+5V_PCBA", "+3V3_MCU", "+3V3_LR"):
    print("  %-10s %s" % (r, "YES" if r in nets else "MISSING"))
print()
print("NOT emitted on purpose (stated, not hidden):")
print("  - RF copper: ADR-137, the antenna attaches at the module")
print("  - Ethernet hardware: none selected, so none emitted")
print("  - SX1280: ADR-153 D3 keeps it on the FLIGHT board, not here")
print("  - LoRa2021 pads left open on BOTH radios: 9/10 (ANT/ANT-2G4, module-side),")
print("    13 (VTCXO output, nothing consumes it), 16/17 (DIO8/DIO7, unused)")
