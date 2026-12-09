"""Connect U_REG pad 4 (GND) to the GND rail by routing EAST, the one empty direction.

MEASURED GEOMETRY -- why east and not west/north/south
    U_REG is WSON-8, 0.5 mm pitch, left pad column at x=38.395:
        pad 1 VIN_GS_PROT  y 19.745
        pad 2 GND          y 19.245
        pad 3 REG_SW       y 18.745   <- switch node
        pad 4 GND          y 18.245   <- must reach GND
    REG_SW leaves pad 3 westward to x=37.752, then south down to y=17.327 before turning
    east to its via at (41.084, 13.995). That vertical segment at x=37.752 WALLS OFF pad 4
    from the west, and the diagonal walls off the north.

    Region occupancy measured (pads + tracks, all layers):
        north of pad 4, x 37.9-38.9 / y 17.0-17.9  ->  REG_SW    BLOCKED
        east  of pad 4, x 39.0-39.9 / y 17.9-18.4  ->  EMPTY      <- the only free way

    So: east from pad 4, then south to the existing GND rail at y=17.995.

WHY NOT A POUR OR A VIA
    Both were tried on this board and measured:
      - a 2-segment bridge south/west -> 2 [clearance] + 1 [tracks_crossing]
      - a GND pour on F.Cu+B.Cu at 0.5 mm clearance -> could not enter the 0.5 mm pad gaps
    The board DOES have 4 copper layers (an earlier note claiming otherwise was wrong), but
    In1/In2 are not ground planes here -- they carry +3V3_MCU, +5V_PCBA and REG_PG tracks --
    so a via would need a plane that does not exist. A direct track is the correct fix.
"""
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb"
# pad4 centre -> EAST (the only free direction) -> onto U_REG pad 9, the GND thermal pad.
# Pad 9 is 0.900 x 1.600 mm centred at (39.345, 18.995), so its BOTTOM edge is y = 18.195.
# Landing at y=17.995 overshot past the pad into empty copper -- measured as [track_dangling].
WAYPOINTS = [(38.395, 18.245), (39.150, 18.245), (39.345, 18.400)]
WIDTH = 0.20


def main():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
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

    for (x1, y1), (x2, y2) in zip(WAYPOINTS, WAYPOINTS[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
        t.SetWidth(pcbnew.FromMM(WIDTH))
        t.SetLayer(pcbnew.B_Cu)
        t.SetNet(gnd)
        b.Add(t)
        print("  GND B.Cu (%.3f,%.3f)->(%.3f,%.3f) w=%.2f" % (x1, y1, x2, y2, WIDTH))

    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s" % BOARD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
