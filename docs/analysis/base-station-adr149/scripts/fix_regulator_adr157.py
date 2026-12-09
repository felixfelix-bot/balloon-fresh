"""ADR-157: U_REG is TPS62163 (fixed 5 V), REG_FB to GND, R_FB1/R_FB2 not fitted.

WHY
    Measured on base_station_routed_final.kicad_pcb: U_REG is a TPS62162 -- which the TI datasheet
    (SLVSAM2 Rev. E §5) lists as FIXED 3.3 V, not 5 V -- carrying a 100k/22.6k divider into REG_FB.
    A divider on a fixed-output device is ignored (FB is internally pulled down; TI recommends
    tying it to AGND), and the same divider against the adjustable TPS62160 would give
    0.8 * (1 + 100/22.6) = 4.34 V, not 5 V. The 5 V rail is real: +5V_PCBA feeds U_LDO, a 3.3 V
    LDO for the MCU.

PHASES (pcbnew 9.0.9: every proxy dies after a Remove; one mutation class per process)
    1  delete R_FB1 and R_FB2, and any track on a net that no longer reaches a pad
    2  relabel U_REG to TPS62163DSGR and tie REG_FB to GND
"""
import os
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb"
INTERIM = "/tmp/bs_nodiv.kicad_pcb"


def phase1():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
        return 2
    gone = []
    for ref in ("R_FB1", "R_FB2"):
        target = None
        for f in b.GetFootprints():
            if str(f.GetReference()) == ref:
                target = f
                break
        if target is None:
            print("  %-6s already absent" % ref)
            continue
        gone.append(ref)
        b.Remove(target)
    print("removed: %s" % (", ".join(gone) or "nothing"))
    b.Save(INTERIM)
    print("saved %s -- phase 1" % INTERIM)
    return 0


def phase2():
    b = pcbnew.LoadBoard(INTERIM)
    if b is None:
        print("REFUSED: interim did not load")
        return 2

    # nets that no longer reach a pad -> orphan tracks
    live = {p.GetNetCode() for f in b.GetFootprints() for p in f.Pads()}
    doomed = [t for t in b.GetTracks() if t.GetNetCode() not in live]
    for t in doomed:
        b.Remove(t)
    print("removed %d orphaned track/via object(s)" % len(doomed))
    b.BuildConnectivity()
    b.Save(INTERIM)
    print("saved %s -- phase 2" % INTERIM)
    return 0


def phase3():
    b = pcbnew.LoadBoard(INTERIM)
    if b is None:
        print("REFUSED: interim did not load")
        return 2

    gnd = None
    for i in range(b.GetNetCount()):
        it = b.GetNetInfo().GetNetItem(i)
        if it and it.GetNetname() == "GND":
            gnd = it
            break
    if gnd is None:
        print("REFUSED: no GND net")
        return 2

    reg = None
    for f in b.GetFootprints():
        if str(f.GetReference()) == "U_REG":
            reg = f
            break
    if reg is None:
        print("REFUSED: U_REG absent")
        return 2

    print("before: value=%r footprint=%s" % (str(reg.GetValue()),
                                             str(reg.GetFPID().GetLibItemName())))
    reg.SetValue("TPS62163DSGR fixed 5V buck (3-17V in, 1A out)")

    # REG_FB -> GND. This is the electrical change; the silkscreen follows from the value.
    fb = None
    for p in reg.Pads():
        if str(p.GetNumber()) == "4" or str(p.GetPinFunction()) == "REG_FB":
            fb = p
            break
    if fb is None:
        print("REFUSED: U_REG pad 4 (REG_FB) not found")
        return 2
    fb.SetNet(gnd)
    print("  REG_FB (pad %s) -> %s" % (fb.GetNumber(), fb.GetNetname()))

    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s (%d bytes) -- phase 3" % (BOARD, os.path.getsize(BOARD)))
    return 0


if __name__ == "__main__":
    sys.exit({"1": phase1, "2": phase2, "3": phase3}[sys.argv[1]]() if len(sys.argv) > 1 else 2)
