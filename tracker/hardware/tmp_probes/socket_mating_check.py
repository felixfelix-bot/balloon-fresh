#!/usr/bin/env python3
"""Measure the wing-socket mating geometry on a real board against the spec.

WHY. The wing joint is the one interface where board thickness is not a free parameter:
ADR-046 s4.3 sizes the routed slot at 0.9 mm +/- 0.10 against a 0.6 mm tab, and
WING-TO-HUB-SOCKET-SPEC s2 pins the land row (4.0 x 1.2 mm lands at 1.8 mm pitch,
1.0 mm inboard from the edge). A thickness change moves the gap the fillet has to fill,
so the interfaces must be measured BEFORE a thinner stack is ordered -- not eyeballed.

WHAT IT MEASURES, per socket (J_W*):
  - each pad's size, position, and distance to the nearest board edge
  - land pitch between consecutive pads
  - whether all four lands sit on ONE face or are duplicated front+back
  - the component keep-out: nearest non-socket courtyard body to the land row
  - the slot-side clearance: whether any copper/part intrudes into the 6.0 mm insertion
    depth plus its 1.0 mm keep-out measured inward from the edge

It reports geometry only. It does NOT decide whether a thickness is acceptable: that
is the stiffness gate (ADR-055 D4 / ADR-062 D6), which is not done.

Usage: socket_mating_check.py <board.kicad_pcb> [--depth 6.0] [--keepout 1.0]
"""
import argparse
import math

import pcbnew

# WING-TO-HUB-SOCKET-SPEC s2 (the hub-side requirement)
LAND_L = 4.0     # along the insertion axis
LAND_W = 1.2     # across
PITCH = 1.8
INBOARD = 1.0    # land centre offset from the hub outer edge
EDGE_CLR = 0.5   # copper-to-perimeter minimum
COMP_KEEP = 1.5  # no component body within 1.5 mm of the land row


def mm(v):
    return v / 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--depth", type=float, default=6.0)
    ap.add_argument("--keepout", type=float, default=1.0)
    args = ap.parse_args()

    board = pcbnew.LoadBoard(args.board)
    poly = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(poly)
    box = board.GetBoardEdgesBoundingBox()
    bx0, by0 = mm(box.GetX()), mm(box.GetY())
    bx1, by1 = bx0 + mm(box.GetWidth()), by0 + mm(box.GetHeight())
    thick = board.GetDesignSettings().GetBoardThickness() / 1e6

    print(f"BOARD {args.board}")
    print(f"outline {mm(box.GetWidth()):.2f} x {mm(box.GetHeight()):.2f} mm, "
          f"thickness {thick:.2f} mm, {board.GetCopperLayerCount()} layers")
    print(f"spec: land {LAND_L} x {LAND_W} mm, pitch {PITCH} mm, "
          f"{INBOARD} mm inboard, edge clr >= {EDGE_CLR} mm")
    print(f"      slot depth {args.depth} mm + {args.keepout} mm keep-out, "
          f"component keep-out {COMP_KEEP} mm\n")

    sockets = sorted((fp for fp in board.GetFootprints()
                      if fp.GetReference().startswith("J_W")),
                     key=lambda f: f.GetReference())
    if not sockets:
        print("NO SOCKETS: no J_W* footprint on this board")
        return 1

    # Every non-socket footprint, for the component keep-out check.
    others = []
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("J_W") or fp.GetReference().startswith("H"):
            continue
        try:
            b = fp.GetCourtyard(pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu
                                else pcbnew.B_CrtYd).BBox()
        except Exception:
            b = fp.GetBoundingBox(False, False)
        if b.GetWidth() and b.GetHeight():
            others.append((fp.GetReference(), mm(b.GetX()), mm(b.GetY()),
                           mm(b.GetX() + b.GetWidth()), mm(b.GetY() + b.GetHeight())))

    fails = []
    for fp in sockets:
        ref = fp.GetReference()
        pads = sorted(fp.Pads(), key=lambda p: p.GetNumber())
        print(f"== {ref}  value={fp.GetValue()}  pads={len(pads)}")
        layers = {board.GetLayerName(p.GetLayer()) for p in pads}
        print(f"   pad layers: {sorted(layers)}")

        cents = []
        for p in pads:
            sz = p.GetSize()
            pos = p.GetPosition()
            w, h = mm(sz.x), mm(sz.y)
            cx, cy = mm(pos.x), mm(pos.y)
            # The two-face land set repeats each pad number on the opposite side at the
            # same XY. Collapse to one CENTRE PER NUMBER, otherwise the pitch check
            # compares a pad with its own mirrored twin and reports 0.00 mm.
            if any(c[0] == p.GetNumber() and abs(c[1] - cx) < 1e-6
                   and abs(c[2] - cy) < 1e-6 for c in cents):
                continue
            cents.append((p.GetNumber(), cx, cy, w, h))
            d_edge = min(cx - bx0, bx1 - cx, cy - by0, by1 - cy)
            flag = "" if d_edge >= EDGE_CLR else "  <-- INSIDE EDGE CLR"
            print(f"   pad {p.GetNumber():>3s}: {w:5.2f} x {h:5.2f} mm at "
                  f"({cx:7.2f}, {cy:7.2f})  centre-to-edge {d_edge:6.2f} mm{flag}")
            if d_edge < EDGE_CLR - 1e-6:
                fails.append(f"{ref} pad {p.GetNumber()} centre {d_edge:.2f} mm from edge "
                             f"(spec >= {EDGE_CLR})")

        # pitch between consecutive pad centres
        for a, b in zip(cents, cents[1:]):
            d = math.hypot(b[1] - a[1], b[2] - a[2])
            ok = abs(d - PITCH) < 0.15
            print(f"   pitch {a[0]}->{b[0]}: {d:5.2f} mm  "
                  f"{'ok' if ok else 'DEVIATES from %.1f' % PITCH}")
            if not ok:
                fails.append(f"{ref} pitch {a[0]}->{b[0]} = {d:.2f} mm "
                             f"(spec {PITCH}, +/-0.15)")

        # land size
        for num, cx, cy, w, h in cents:
            got = sorted((round(w, 2), round(h, 2)))
            want = sorted((LAND_L, LAND_W))
            if got != want:
                fails.append(f"{ref} pad {num} size {got} != spec {want}")

        # THE SLOT is the interface at the edge, not the lands. The footprint defines the
        # slot as Edge.Cuts geometry on the footprint's own datum, and the lands flank it
        # (4.0 mm long at local x=+1.0..+5.0). WING-TO-HUB-SOCKET-SPEC s4: the interface
        # edge "must be the slot's centre line". An earlier version of this check required
        # the LANDS to touch the edge -- that reported 1.05 mm "short" on all four sockets
        # and was a FALSE POSITIVE: a land at the interface edge would have no slot to sit
        # beside. Measured here instead, from the real Edge.Cuts geometry.
        slot = [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
        if slot:
            sx0 = min(mm(g.GetBoundingBox().GetX()) for g in slot)
            sx1 = max(mm(g.GetBoundingBox().GetX()) + mm(g.GetBoundingBox().GetWidth())
                      for g in slot)
            sy0 = min(mm(g.GetBoundingBox().GetY()) for g in slot)
            sy1 = max(mm(g.GetBoundingBox().GetY()) + mm(g.GetBoundingBox().GetHeight())
                      for g in slot)
            gap_l, gap_r = sx0 - bx0, bx1 - sx1
            gap_t, gap_b = sy0 - by0, by1 - sy1
            if min(gap_l, gap_r, gap_t, gap_b) < -0.05:
                # slot runs outward through the edge in its short direction
                pass
            long_dir = "x" if (sx1 - sx0) > (sy1 - sy0) else "y"
            width = min(sx1 - sx0, sy1 - sy0) - 0.05   # minus the 0.05 outline stroke
            depth = max(sx1 - sx0, sy1 - sy0)
            print(f"   slot: {width:.2f} mm wide x {depth:.2f} mm deep, centred "
                  f"({'x' if abs((sy0+sy1)/2 - (by0+by1)/2) < 1 else 'y'} axis)")
            if not (abs(width - 0.9) <= 0.10):
                fails.append(f"{ref} slot width {width:.2f} mm (spec 0.9 +/-0.10)")
            if not (abs(depth - args.depth) <= 0.25):
                fails.append(f"{ref} slot depth {depth:.2f} mm (spec {args.depth})")
            # the slot must reach its own edge: one side flush with the outline
            reach = min(abs(gap_l), abs(gap_r), abs(gap_t), abs(gap_b))
            print(f"   slot-to-nearest-edge: {reach:.2f} mm "
                  f"({'REACHES the edge' if reach <= 0.10 else 'stops short'})")
            if reach > 0.10:
                fails.append(f"{ref} slot stops {reach:.2f} mm short of every edge "
                             f"(spec: the interface edge is the slot centre line)")

        # component keep-out from this socket's land row
        lx0 = ly0 = lx1 = ly1 = 0.0
        if cents:
            lx0 = min(c[1] - c[3] / 2 for c in cents)
            lx1 = max(c[1] + c[3] / 2 for c in cents)
            ly0 = min(c[2] - c[4] / 2 for c in cents)
            ly1 = max(c[2] + c[4] / 2 for c in cents)
            worst = None
            for name, ox0, oy0, ox1, oy1 in others:
                dx = max(lx0 - ox1, ox0 - lx1, 0.0)
                dy = max(ly0 - oy1, oy0 - ly1, 0.0)
                d = math.hypot(dx, dy)
                if worst is None or d < worst[1]:
                    worst = (name, d)
            if worst:
                ok = worst[1] >= COMP_KEEP
                print(f"   nearest component body: {worst[0]} at {worst[1]:.2f} mm  "
                      f"{'ok' if ok else 'INSIDE %.1f mm keep-out' % COMP_KEEP}")
                if not ok:
                    fails.append(f"{ref} component {worst[0]} at {worst[1]:.2f} mm "
                                 f"(spec >= {COMP_KEEP})")

        # insertion-depth corridor: inward from the nearest edge
        if cents:
            cx_mid = sum(c[1] for c in cents) / len(cents)
            cy_mid = sum(c[2] for c in cents) / len(cents)
            d_l, d_r = cx_mid - bx0, bx1 - cx_mid
            d_t, d_b = cy_mid - by0, by1 - cy_mid
            near = min((d_l, "left"), (d_r, "right"), (d_t, "top"), (d_b, "bottom"))
            print(f"   nearest edge: {near[1]} at {near[0]:.2f} mm "
                  f"(land centre spec {INBOARD})")
            corridor = args.depth + args.keepout
            intruders = []
            for name, ox0, oy0, ox1, oy1 in others:
                if near[1] in ("left", "right"):
                    band = (bx0, bx0 + corridor) if near[1] == "left" else (bx1 - corridor, bx1)
                    if ox1 > band[0] and ox0 < band[1] and oy0 < ly1 and oy1 > ly0:
                        intruders.append(name)
                else:
                    band = (by0, by0 + corridor) if near[1] == "top" else (by1 - corridor, by1)
                    if oy1 > band[0] and oy0 < band[1] and ox0 < lx1 and ox1 > lx0:
                        intruders.append(name)
            print(f"   {corridor:.1f} mm insertion corridor ({args.depth}+{args.keepout}): "
                  f"{'CLEAR' if not intruders else 'INTRUDED by ' + ', '.join(intruders)}")
            if intruders:
                fails.append(f"{ref} insertion corridor intruded by {intruders}")
        print()

    print("== VERDICT ==")
    if not fails:
        print("all measured socket interfaces match the spec")
        return 0
    for f in fails:
        print("FAIL: " + f)
    print(f"\n{len(fails)} deviation(s). A thickness change moves the slot/tab gap; "
          f"fix geometry before ordering a thinner stack.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
