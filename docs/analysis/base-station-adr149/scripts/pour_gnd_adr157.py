"""Revert the bad bridge and close the GND gap with a pour instead of a hand-drawn path.

WHY THE STRAIGHT BRIDGE WAS WRONG
    The two dangling GND ends are at (38.303, 19.153) and (38.395, 17.594). A straight track
    between them passes through (38.395, 18.745) -- exactly where U_REG pad 3 (REG_SW) sits.
    Measured DRC after that attempt: 2 shorting_items (REG_SW/GND) and 1 tracks_crossing. The
    two ends are on OPPOSITE SIDES of the switch node; no direct path exists at this width.

WHY A POUR
    A GND pour flows around obstacles instead of through them, so it closes the gap without a
    hand-found corridor. Measured on this board before this change: 0 zones, 397 tracks -- the
    ground was carried entirely by tracks, which is why deleting two resistors orphaned copper.

ORDER (measured on this project before)
    A plane placed BEFORE routing breaks connectivity because the DSN does not carry zone
    connectivity. Placed AFTER routing it closes pads. This board is already routed.
"""
import os
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb"
BAD_BRIDGE = ((38.3028, 19.1528), (38.3950, 17.5940))
INSET = 0.5


def main():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
        return 2

    # --- 1. remove the bridge this script's predecessor added ---
    (ax, ay), (ex, ey) = BAD_BRIDGE
    dropped = 0
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_TRACE_T:
            continue
        s, e = t.GetStart(), t.GetEnd()
        pts = {(round(pcbnew.ToMM(s.x), 3), round(pcbnew.ToMM(s.y), 3)),
               (round(pcbnew.ToMM(e.x), 3), round(pcbnew.ToMM(e.y), 3))}
        if pts == {(round(ax, 3), round(ay, 3)), (round(ex, 3), round(ey, 3))}:
            b.Remove(t)
            dropped += 1
    print("removed %d bad bridge track(s)" % dropped)

    b.Save(BOARD)
    del b
    print("phase 1 done -- re-run with 'pour' for phase 2 (a reload in this session dies)")
    return 0


def pour():
    # --- 2. fresh process: pour GND, then fill ---
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not reload")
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

    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
    W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

    existing = {b.GetArea(i).GetLayer() for i in range(b.GetAreaCount())}
    for lay, lname in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu")):
        if lay in existing:
            print("  %s already has a zone" % lname)
            continue
        z = pcbnew.ZONE(b)
        z.SetNet(gnd)
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x0 + INSET, y0 + INSET), (x0 + W - INSET, y0 + INSET),
                     (x0 + W - INSET, y0 + H - INSET), (x0 + INSET, y0 + H - INSET)):
            o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        b.Add(z)
        print("  declared GND zone on %s, %.1f x %.1f mm" % (lname, W - 2 * INSET, H - 2 * INSET))

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("zones: %d, filled" % len(b.Zones()))
    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s (%d bytes)" % (BOARD, os.path.getsize(BOARD)))
    return 0


if __name__ == "__main__":
    sys.exit(pour() if len(sys.argv) > 1 and sys.argv[1] == "pour" else main())
