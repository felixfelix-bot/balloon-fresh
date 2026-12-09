"""Close the last GND gap at R_FB1's old site and remove the two orphaned vias.

WHY A TRACK, NOT A POUR
    The unconnected item is between two B.Cu GND tracks at (38.303, 19.153) and (38.395, 17.594).
    R_FB1 used to sit between them; deleting it left a 1.6 mm gap in the ground connection.
    A short B.Cu GND track bridges it exactly where the resistor was -- same layer, same net,
    0.20 mm wide like its neighbours.

    The two dangling vias fed the divider from F.Cu and now connect on one layer only. They are
    drill cost and antenna stubs; they go.
"""
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb"
VIA_CLEAN = [(10.1650, 8.5448), (12.1850, 14.5751)]
BRIDGE = ((38.3028, 19.1528), (38.3950, 17.5940))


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

    # --- remove the orphaned vias (match by position, 0.01 mm) ---
    dropped = []
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_VIA_T:
            continue
        p = t.GetPosition()
        px, py = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        if any(abs(px - x) < 0.01 and abs(py - y) < 0.01 for x, y in VIA_CLEAN):
            dropped.append((t.GetNetname(), px, py))
            b.Remove(t)
    for net, x, y in dropped:
        print("  removed orphan via %-12s (%.3f, %.3f)" % (net, x, y))

    # --- bridge the ground gap where R_FB1 used to be ---
    (ax, ay), (ex, ey) = BRIDGE
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(ax), pcbnew.FromMM(ay)))
    t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(ex), pcbnew.FromMM(ey)))
    t.SetWidth(pcbnew.FromMM(0.20))
    t.SetLayer(pcbnew.B_Cu)
    t.SetNet(gnd)
    b.Add(t)
    print("  bridge GND B.Cu (%.3f, %.3f) -> (%.3f, %.3f), %.2f mm"
          % (ax, ay, ex, ey, ((ex - ax) ** 2 + (ey - ay) ** 2) ** 0.5))

    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s" % BOARD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
