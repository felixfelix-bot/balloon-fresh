"""Close the dangling GND stubs the divider removal left behind.

WHY
    Deleting R_FB1/R_FB2 removed the pads those stubs used to reach, so six track ends and one
    net now terminate in air. They are real copper that leads nowhere: the fab drills and plates
    them and they radiate. The fix is to delete copper whose endpoints no longer touch a pad,
    a via or another track -- iteratively, because removing one stub can orphan the next.

METHOD (not a heuristic distance)
    Build a set of "anchors": every pad position and every via position. A track is kept only if
    BOTH endpoints are an anchor or lie on another kept track's end. Repeat until stable, then
    report what survived. Refuses if it would remove more than 12 objects, which would mean the
    board was already broken rather than stubbed.
"""
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb"
EPS = 0.02


def key(v):
    return (round(pcbnew.ToMM(v.x), 3), round(pcbnew.ToMM(v.y), 3))


def main():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
        return 2

    anchors = set()
    for f in b.GetFootprints():
        for p in f.Pads():
            anchors.add(key(p.GetPosition()))
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            anchors.add(key(t.GetPosition()))

    tracks = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
    print("anchors %d, tracks %d" % (len(anchors), len(tracks)))

    removed_total = []
    changed = True
    while changed:
        changed = False
        reach = set(anchors)
        for t in tracks:
            if t in removed_total:
                continue
            reach.add(key(t.GetStart()))
            reach.add(key(t.GetEnd()))
        for t in tracks:
            if t in removed_total:
                continue
            a, e = key(t.GetStart()), key(t.GetEnd())
            # a track that is itself the only thing touching its own end is dangling
            others = [o for o in tracks if o is not t and o not in removed_total]
            a_ok = a in anchors or any(key(o.GetStart()) == a or key(o.GetEnd()) == a for o in others)
            e_ok = e in anchors or any(key(o.GetStart()) == e or key(o.GetEnd()) == e for o in others)
            if not (a_ok and e_ok):
                removed_total.append(t)
                changed = True

    if len(removed_total) > 12:
        print("REFUSED: %d tracks would be removed -- that is not a stub cleanup"
              % len(removed_total))
        return 1

    for t in removed_total:
        print("  remove %-12s %s len %.2f mm"
              % (t.GetNetname(), "%.3f,%.3f" % (pcbnew.ToMM(t.GetStart().x),
                                               pcbnew.ToMM(t.GetStart().y)),
                 pcbnew.ToMM(t.GetLength())))
        b.Remove(t)
    print("removed %d dangling track(s)" % len(removed_total))

    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s" % BOARD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
