"""Give U_REG pad 4 a real GND path on the dual-LR2021 board, and drop an orphan via.

GEOMETRY (measured, not guessed)
    U_REG is WSON-8, pad column at x=38.395 (left) and x=40.295 (right).
      pad 2 GND     (38.395, 19.245)
      pad 3 REG_SW  (38.395, 18.745)   <-- sits between pad 4 and pad 2
      pad 4 GND     (38.395, 18.245)   <-- tied to GND by ADR-158, no copper yet
    Existing GND rail on B.Cu runs (37.178,19.153) -> (37.762,19.153).
    REG_SW occupies y=18.670 horizontally for x 37.752..38.320 and vertically at x=37.752.

    A straight pad-4 -> pad-2 link would cross pad 3. So the route goes LEFT at y=18.245
    (below the REG_SW horizontal), UP at x=37.40 (left of the REG_SW vertical), then RIGHT
    onto the GND rail. Three 0.20 mm segments.

REFUSES
    If any segment lands closer than 0.20 mm to a non-GND pad after the fact, DRC says so and
    this script is re-run, not trusted.
"""
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb"
WAYPOINTS = [(38.395, 18.245), (37.400, 18.245), (37.400, 19.153)]
ORPHAN_VIA = (10.1650, 8.5448)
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

    dropped = 0
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_VIA_T:
            continue
        p = t.GetPosition()
        if abs(pcbnew.ToMM(p.x) - ORPHAN_VIA[0]) < 0.01 and abs(pcbnew.ToMM(p.y) - ORPHAN_VIA[1]) < 0.01:
            netname = t.GetNetname()
            b.Remove(t)
            dropped += 1
            print("  removed orphan via %s at %.3f,%.3f" % (netname, *ORPHAN_VIA))

    for (x1, y1), (x2, y2) in zip(WAYPOINTS, WAYPOINTS[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
        t.SetWidth(pcbnew.FromMM(WIDTH))
        t.SetLayer(pcbnew.B_Cu)
        t.SetNet(gnd)
        b.Add(t)
        print("  GND B.Cu (%.3f,%.3f)->(%.3f,%.3f)" % (x1, y1, x2, y2))

    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s (%d via(s) removed, %d segment(s) added)"
          % (BOARD, dropped, len(WAYPOINTS) - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
