"""Pour GND on both outer layers so pad 4 reaches the plane without a hand-drawn corridor.

WHY A POUR AND NOT A TRACK
    Measured on this board: a hand-routed 2-segment bridge from U_REG pad 4 to the GND rail
    produced 2 [clearance] + 1 [tracks_crossing]. The WSON-8 pad column at x=38.395 has
    REG_SW sandwiched between pad 4 and pad 2, so every short direct path crosses it.
    A pour flows around obstacles instead.

WHY IT CANNOT BE DONE IN THE SAME PROCESS AS A REMOVE
    pcbnew 9.0.9: the active board gets a stale view after SetLayer/Remove, and ZONE.SetLayer()
    has been measured to be silently discarded (both zones landed on F.Cu once already).
    So the layer is forced at TEXT level afterwards if the API does not take, and verified by
    re-reading the file -- GetLayerName() is not trusted.
"""
import re
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb"
INSET = 0.5


def pour():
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

    if b.GetAreaCount():
        print("  %d zone(s) already present -- not adding duplicates" % b.GetAreaCount())
        return 0

    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
    W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

    zones = []
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b)
        z.SetNet(gnd)
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x0 + INSET, y0 + INSET), (x0 + W - INSET, y0 + INSET),
                     (x0 + W - INSET, y0 + H - INSET), (x0 + INSET, y0 + H - INSET)):
            o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        b.Add(z)
        zones.append(z)
    print("  declared %d GND zone(s)" % len(zones))

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s" % BOARD)
    return 0


def fix_layers():
    """Force distinct layers at text level and verify by reading the file."""
    src = open(BOARD).read()
    starts = [m.start() for m in re.finditer(r"\n\t\(zone\n", src)]
    if len(starts) < 2:
        print("REFUSED: %d zone blocks, expected 2" % len(starts))
        return 1
    head, tail = src[:starts[1]], src[starts[1]:]
    if '(layer "F.Cu")' in tail[:400]:
        tail = tail.replace('(layer "F.Cu")', '(layer "B.Cu")\n\t\t(priority 1)', 1)
        open(BOARD, "w").write(head + tail)
        print("  forced second zone to B.Cu, priority 1")
    src = open(BOARD).read()
    for m in re.finditer(r"\n\t\(zone\n", src):
        seg = src[m.start():m.start() + 300]
        lay = re.search(r'\(layer "([^"]+)"\)', seg)
        print("  zone layer = %s" % (lay.group(1) if lay else "?"))
    return 0


if __name__ == "__main__":
    sys.exit(fix_layers() if len(sys.argv) > 1 else pour())
