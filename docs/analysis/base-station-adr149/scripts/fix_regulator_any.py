"""Apply the ADR-158 regulator fix to any base-station board.

WHY
    ADR-158 established that U_REG must be the fixed 5 V TPS62163 with REG_FB tied to GND and no
    divider. That fix was applied only to base_station_routed_final.kicad_pcb. The ADR-153 board
    (base_station_dual_lr2021_62x50.kicad_pcb) is the current board of record for the two-LR2021
    layout and carries the SAME defect: U_REG = TPS62162 (fixed 3.3 V per TI SLVSAM2 Rev E) with
    R_FB1 100k / R_FB2 22.6k into REG_FB. Fixing one board and leaving the other is how a defect
    survives a "fix".

PHASES (pcbnew 9.0.9: every proxy dies after a Remove; one mutation class per process)
    1  delete R_FB1/R_FB2, sweep copper whose endpoints no longer touch a pad/via/track
    2  relabel U_REG and tie REG_FB to GND
    3  report what DRC says; never claim clean

USAGE
    python3 fix_regulator_any.py <board> 1
    python3 fix_regulator_any.py <board> 2
"""
import sys

import pcbnew

EPS = 0.02


def key(v):
    return (round(pcbnew.ToMM(v.x), 3), round(pcbnew.ToMM(v.y), 3))


def _gnd(b):
    for i in range(b.GetNetCount()):
        it = b.GetNetInfo().GetNetItem(i)
        if it and it.GetNetname() == "GND":
            return it
    return None


def phase1(board):
    b = pcbnew.LoadBoard(board)
    if b is None:
        print("REFUSED: board did not load")
        return 2

    gone = []
    for ref in ("R_FB1", "R_FB2"):
        t = next((f for f in b.GetFootprints() if str(f.GetReference()) == ref), None)
        if t is None:
            print("  %-6s already absent" % ref)
            continue
        gone.append(ref)
        b.Remove(t)
    print("removed: %s" % (", ".join(gone) or "nothing"))

    # pcbnew 9.0.9: after any Remove() every footprint handle is dead (SwigPyObject has no .Pads).
    # So the sweep must run in a FRESH process -- save here and let phase '1b' do the copper.
    b.Save(board)
    print("saved %s -- phase 1 (reload needed before sweeping copper)" % board)
    return 0


def phase1b(board):
    b = pcbnew.LoadBoard(board)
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
    dead, changed = [], True
    while changed:
        changed = False
        for t in tracks:
            if t in dead:
                continue
            a, e = key(t.GetStart()), key(t.GetEnd())
            others = [o for o in tracks if o is not t and o not in dead]
            a_ok = a in anchors or any(key(o.GetStart()) == a or key(o.GetEnd()) == a for o in others)
            e_ok = e in anchors or any(key(o.GetStart()) == e or key(o.GetEnd()) == e for o in others)
            if not (a_ok and e_ok):
                dead.append(t)
                changed = True

    if len(dead) > 12:
        print("REFUSED: %d tracks would go -- not a stub cleanup" % len(dead))
        return 1
    for t in dead:
        b.Remove(t)
    print("removed %d orphaned track(s)" % len(dead))

    b.BuildConnectivity()
    b.Save(board)
    print("saved %s -- phase 1" % board)
    return 0


def phase2(board):
    b = pcbnew.LoadBoard(board)
    if b is None:
        print("REFUSED: board did not load")
        return 2
    gnd = _gnd(b)
    if gnd is None:
        print("REFUSED: no GND net")
        return 2
    reg = next((f for f in b.GetFootprints() if str(f.GetReference()) == "U_REG"), None)
    if reg is None:
        print("REFUSED: U_REG absent")
        return 2

    print("before: %r" % str(reg.GetValue()))
    reg.SetValue("TPS62163DSGR fixed 5V buck (3-17V in, 1A out)")
    fb = next((p for p in reg.Pads()
               if str(p.GetNumber()) == "4" or str(p.GetPinFunction()) == "REG_FB"), None)
    if fb is None:
        print("REFUSED: U_REG pad 4 (REG_FB) not found")
        return 2
    fb.SetNet(gnd)
    print("  REG_FB (pad %s) -> %s" % (fb.GetNumber(), fb.GetNetname()))

    # orphans: nets no longer reaching any pad
    live = {p.GetNetCode() for f in b.GetFootprints() for p in f.Pads()}
    dead = [t for t in b.GetTracks() if t.GetNetCode() not in live]
    for t in dead:
        b.Remove(t)
    print("  swept %d orphaned object(s)" % len(dead))

    b.BuildConnectivity()
    b.Save(board)
    print("saved %s -- phase 2" % board)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    sys.exit({"1": phase1, "1b": phase1b, "2": phase2}[sys.argv[2]](sys.argv[1]))
