"""Net the two LoRa2021 modules from the vendor pin table. No invented assignments.

AUTHORITY (read, not assumed)
    docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf, section 7 "Pin definition",
    which describes the module actually on the board:
      LoRa2021_Castellated, 18-pin, 19.81 x 14.98 mm, 1.29 mm pitch, 1.8-3.6 V.

    Pin table, verbatim from the datasheet:
        pin 1        VCC
        pin 2,8,11,12,18  GND
        pin 3        MISO
        pin 4        MOSI
        pin 5        SCK
        pin 6        NSS
        pin 7        BUSY
        pin 9        ANTA            (sub-GHz antenna, external 50 ohm)
        pin 10       ANT 2.4/S_ANTA  (2.4 GHz / S-band antenna, external 50 ohm)
        pin 13       VTCXO           (power for an external TCXO)
        pin 14       RST
        pin 15       DIO9
        pin 16       DIO8
        pin 17       DIO7

WHY THIS FILE EXISTS
    ADR-153 placed the two radios with 0 of 18 pads netted and said so: "No net assignment to
    the new parts' SPI/RF pads -- that is netlist work and needs the schematic". That was honest
    but it left the board unable to do anything. The pin table is in the repo, so the assignment
    is now derivable rather than invented.

WHAT IS **NOT** CLAIMED
    * **Pin-1 orientation is still unverified.** `LoRa2021_Castellated.kicad_mod` carries no body
      outline and no pin-1 marker; the vendor land file has none either. The pad NUMBERS are exact
      but which physical end is pin 1 is not proven. This script therefore assigns nets by pad
      NUMBER and records that the orientation must be confirmed against the module's own marking
      before the board is ordered. Netting by number is correct; assuming number 1 is at a
      particular end is not.
    * No antenna routing. ADR-137: the antenna attaches at the module, not on our laminate. Pads 9
      and 10 get named nets (`LR1_ANT_SUBGHZ`, `LR1_ANT_2G4`) so the modules are electrically
      complete and the intent is explicit, but no copper runs to them.
    * No schematic. The generator does not yet carry LR2021 symbols; this nets the BOARD, and a
      parity gate will correctly report the two artifacts disagreeing. That is the honest state.

ELECTRICAL DECISIONS, each with its reason
    * VCC (pin 1) -> +3V3_MCU. Datasheet voltage range 1.8-3.6 V; the module must NOT see the 5 V
      rail. At 3.3 V the module delivers 22 dBm at 868 MHz / 21 dBm at 433 (datasheet s8).
    * VTCXO (pin 13) -> +3V3_MCU. It supplies an EXTERNAL TCXO; this module's TCXO is internal
      (datasheet s2: "0.5 ppm TCXO"), so the pin is left on the rail rather than floating.
    * GND (2,8,11,12,18) -> GND.
    * SPI (3 MISO, 4 MOSI, 5 SCK, 6 NSS) and 7 BUSY -> the shared SPI bus nets, per radio.
      Each radio gets its OWN NSS; they share SCK/MOSI/MISO.
    * RST (14) -> per-radio reset.
    * DIO7/8/9 (17/16/15) -> per-radio IRQ nets. Datasheet calls them "multipurpose digital
      interface"; they are the interrupt/status lines a driver polls.
"""
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb"

# pad number -> (signal role, net name for radio 1, net name for radio 2)
# Roles come from the datasheet pin table; net names are this board's convention.
PINS = {
    "1":  ("VCC",   "+3V3_MCU",        "+3V3_MCU"),
    "2":  ("GND",   "GND",             "GND"),
    "8":  ("GND",   "GND",             "GND"),
    "11": ("GND",   "GND",             "GND"),
    "12": ("GND",   "GND",             "GND"),
    "18": ("GND",   "GND",             "GND"),
    "3":  ("MISO",  "SPI_MISO",        "SPI_MISO"),
    "4":  ("MOSI",  "SPI_MOSI",        "SPI_MOSI"),
    "5":  ("SCK",   "SPI_SCK",         "SPI_SCK"),
    "6":  ("NSS",   "LR1_NSS",         "LR2_NSS"),
    "7":  ("BUSY",  "LR1_BUSY",        "LR2_BUSY"),
    "9":  ("ANTA",  "LR1_ANT_SUBGHZ",  "LR2_ANT_SUBGHZ"),
    "10": ("ANT2G4", "LR1_ANT_2G4",    "LR2_ANT_2G4"),
    "13": ("VTCXO", "+3V3_MCU",        "+3V3_MCU"),
    "14": ("RST",   "LR1_RST",         "LR2_RST"),
    "15": ("DIO9",  "LR1_DIO9",        "LR2_DIO9"),
    "16": ("DIO8",  "LR1_DIO8",        "LR2_DIO8"),
    "17": ("DIO7",  "LR1_DIO7",        "LR2_DIO7"),
}

RADIOS = ("U_LR1", "U_LR2")


def get_or_add_net(b, name):
    """Return the net, creating it if absent.

    FindNet() returns a stale/dead proxy on pcbnew 9.0.9 -- measured: it reported a net that
    could not be used, and the assignment silently fell to net 0. So the net is created
    explicitly via NETINFO_ITEM and the result is re-fetched from GetNetInfo() by name.
    """
    for i in range(b.GetNetCount()):
        it = b.GetNetInfo().GetNetItem(i)
        if it and it.GetNetname() == name:
            return it
    ni = pcbnew.NETINFO_ITEM(b, name)
    b.Add(ni)
    for i in range(b.GetNetCount()):
        it = b.GetNetInfo().GetNetItem(i)
        if it and it.GetNetname() == name:
            return it
    return None


def main():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
        return 2

    before = {}
    for ref in RADIOS:
        fp = next((f for f in b.GetFootprints() if str(f.GetReference()) == ref), None)
        if fp is None:
            print("REFUSED: %s absent" % ref)
            return 2
        before[ref] = (str(fp.GetValue()), str(fp.GetFPID().GetLibItemName()),
                       len(list(fp.Pads())), sum(1 for p in fp.Pads() if p.GetNetCode() != 0))
        print("%s: %s (%s) pads %d, netted %d"
              % (ref, before[ref][0], before[ref][1], before[ref][2], before[ref][3]))

    # every net must exist before we assign, or the assignment silently lands on net 0
    needed = set()
    for ref_i, ref in enumerate(RADIOS):
        for pad, (role, n1, n2) in PINS.items():
            needed.add((n1, n2)[ref_i])
    for name in sorted(needed):
        n = get_or_add_net(b, name)
        if n is None or n.GetNetname() != name:
            print("REFUSED: cannot create net %r" % name)
            return 2
    print("nets present: %d" % len(needed))

    assigned = 0
    for ref_i, ref in enumerate(RADIOS):
        fp = next(f for f in b.GetFootprints() if str(f.GetReference()) == ref)
        for p in fp.Pads():
            num = str(p.GetNumber())
            if num not in PINS:
                print("  %s pad %s has NO datasheet role -- left unnetted" % (ref, num))
                continue
            role, n1, n2 = PINS[num]
            name = (n1, n2)[ref_i]
            net = get_or_add_net(b, name)
            p.SetNet(net)
            assigned += 1
        print("  %s: %d pads assigned" % (ref, sum(1 for p in fp.Pads() if p.GetNetCode() != 0)))

    b.BuildConnectivity()
    b.Save(BOARD)
    print("assigned %d pad-net pairs; saved %s" % (assigned, BOARD))
    for ref in RADIOS:
        fp = next(f for f in b.GetFootprints() if str(f.GetReference()) == ref)
        print("%s now: %d of %d netted"
              % (ref, sum(1 for p in fp.Pads() if p.GetNetCode() != 0), len(list(fp.Pads()))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
