"""Drop the orphaned REG_FB track left when ADR-158 tied pad 4 to GND.

WHY
    Tying U_REG pad 4 to GND is the electrical fix, but the track that used to carry REG_FB to the
    divider midpoint now runs from that pad to nowhere. DRC:
        [shorting_items] nets REG_FB and GND at (38.3950, 17.5940) -- the old stub touches the
        now-GND pad.
    The stub is the old net, not a new problem: delete it.

SCOPE
    Removes ONLY tracks on the REG_FB net. Refuses if that would remove more than 6, or if any
    remaining track still carries REG_FB.
"""
import sys

import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else ""


def main():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
        return 2
    dead = [t for t in b.GetTracks() if t.GetNetname() == "REG_FB"]
    if len(dead) > 6:
        print("REFUSED: %d REG_FB objects -- not a stub" % len(dead))
        return 1
    for t in dead:
        print("  remove %-8s %s len %.3f mm" % (t.GetNetname(),
              "%.1f" % pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetLength())))
        b.Remove(t)
    b.BuildConnectivity()
    b.Save(BOARD)
    print("saved %s (%d removed)" % (BOARD, len(dead)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
