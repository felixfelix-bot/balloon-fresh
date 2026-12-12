#!/usr/bin/env python3
"""Measure the wing-socket mating geometry on a real board against the spec.

WHY. The wing joint is the one interface where board thickness is not a free parameter:
ADR-046 s4.3 sizes the slot at 0.9 mm +/- 0.10 against a 0.6 mm tab, and
WING-TO-HUB-SOCKET-SPEC s2 pins the land row (4.0 x 1.2 mm lands at 1.8 mm pitch,
1.0 mm inboard from the edge). A thickness change moves the gap the fillet has to fill,
so the interfaces must be measured BEFORE a thinner stack is ordered -- not eyeballed.

WHAT IT MEASURES, per socket (J_W*):
  - each pad's size, position, and distance to the nearest board edge
  - land pitch between consecutive pads
  - whether all four lands sit on ONE face or are duplicated front+back
  - the SLOT/NOTCH geometry from the footprint's own Edge.Cuts, its width, depth and
    whether it reaches its edge
  - the component keep-out: nearest non-socket courtyard body to the land row
  - the slot-side clearance: whether any copper or part intrudes into the insertion
    depth plus its keep-out, measured inward from the edge

It reports geometry only. It does NOT decide whether a thickness is acceptable: that is
the stiffness gate (ADR-055 D4 / ADR-062 D6), which is not done.

DEFECT PRESERVED ON PURPOSE -- `--v1` reproduces the FIRST version of this checker, which
required the four LANDS to reach the interface edge and therefore reported "1.05 mm short"
on all four sockets. That was a false positive: the SLOT is the interface at the edge and
the lands flank it, so a land touching the edge would have no slot beside it. It is kept
rather than deleted because it is the same defect class as a gate that cannot reach its
own inputs: it reported a measurement it never made. Run `--v1` to see it.

Usage: socket_mating_check.py <board> [--depth 6.0] [--keepout 1.0] [--v1]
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
    ap.add_argument("--v1", action="store_true",
                    help="reproduce the FIRST checker's land-reaches-edge test (a known "
                         "false positive, kept as a regression exhibit)")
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

        if args.v1:
            # PRESERVED REGRESSION EXHIBIT. This is what the first version did: it required
            # the LANDS to reach the edge, which reports 1.05 mm "short" on all four sockets
            # and is a FALSE POSITIVE. Reproduced behind a flag rather than deleted, because
            # a checker that cannot reach its own input reports a defect it never measured.
            ext = {}
            for p in pads:
                bb = p.GetBoundingBox()
                n = p.GetNumber()
                x0, y0 = mm(bb.GetX()), mm(bb.GetY())
                x1, y1 = x0 + mm(bb.GetWidth()), y0 + mm(bb.GetHeight())
                if n in ext:
                    ext[n] = (min(ext[n][0], x0), min(ext[n][1], y0),
                              max(ext[n][2], x1), max(ext[n][3], y1))
                else:
                    ext[n] = (x0, y0, x1, y1)
            reach = min(min(e[0] for e in ext.values()) - bx0,
                        bx1 - max(e[2] for e in ext.values()),
                        min(e[1] for e in ext.values()) - by0,
                        by1 - max(e[3] for e in ext.values()))
            print(f"   [v1] land outer end: {reach:5.2f} mm from the nearest edge "
                  f"({'REACHES' if reach <= 0.05 else 'STOPS SHORT'})")
            if reach > 0.05:
                fails.append(f"[v1 FALSE POSITIVE] {ref} land outer end stops {reach:.2f} mm "
                             f"short of an edge -- the lands flank the slot, they are not "
                             f"the interface")
            continue

        # THE SLOT is the interface at the edge, not the lands. The footprint defines the
        # slot as Edge.Cuts geometry on the footprint's own datum, and the lands flank it
        # (4.0 mm long at local x=+1.0..+5.0). WING-TO-HUB-SOCKET-SPEC s4: the interface
        # edge "must be the slot's centre line". An earlier version of this check required
        # the LANDS to touch the edge -- that reported 1.05 mm "short" on all four sockets
        # and was a FALSE POSITIVE: a land at the interface edge would have no slot to sit
        # beside. Measured here instead, from the real Edge.Cuts geometry.
        slot = [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
        # The router follows the Edge.Cuts CENTRELINE; the 0.05 mm line width is a drawing
        # artefact. Use segment endpoints, not bounding boxes: a bbox inflates every
        # dimension by half the stroke width and reported 0.025 mm clearance where the cut
        # is actually 0.050 mm from copper. (Measured discrepancy, caught by re-deriving.)
        seg_pts = [(mm(g.GetStart().x), mm(g.GetStart().y),
                    mm(g.GetEnd().x), mm(g.GetEnd().y)) for g in slot]
        if slot:
            sx0 = min(min(a, c) for a, b, c, d in seg_pts)
            sx1 = max(max(a, c) for a, b, c, d in seg_pts)
            sy0 = min(min(b, d) for a, b, c, d in seg_pts)
            sy1 = max(max(b, d) for a, b, c, d in seg_pts)
            gap_l, gap_r = sx0 - bx0, bx1 - sx1
            gap_t, gap_b = sy0 - by0, by1 - sy1
            if min(gap_l, gap_r, gap_t, gap_b) < -0.05:
                # slot runs outward through the edge in its short direction
                pass
            long_dir = "x" if (sx1 - sx0) > (sy1 - sy0) else "y"
            width = min(sx1 - sx0, sy1 - sy0)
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

            # COPPER-TO-SLOT CLEARANCE. JLCPCB requires >= 0.2 mm from a routed slot wall
            # (docs/analysis/wing-fab-cost.md s7). This check was MISSING from the first
            # version -- the consultant found the 0.05 mm value, not this script.
            # Measured against the real pad bounding boxes, per wall.
            if (sx1 - sx0) < (sy1 - sy0):
                walls, axis = (sx0, sx1), 0        # slot runs along y; walls are x
            else:
                walls, axis = (sy0, sy1), 1        # slot runs along x; walls are y
            worst = None
            for p in pads:
                bb = p.GetBoundingBox()
                px0, py0 = mm(bb.GetX()), mm(bb.GetY())
                px1, py1 = px0 + mm(bb.GetWidth()), py0 + mm(bb.GetHeight())
                lo, hi = (px0, px1) if axis == 0 else (py0, py1)
                for w in walls:
                    d = min(abs(lo - w), abs(hi - w))
                    if worst is None or d < worst[1]:
                        worst = (f"pad {p.GetNumber()}", d, w)
            if worst:
                ok = worst[1] >= 0.2 - 1e-6
                print(f"   copper-to-slot: {worst[1]:.3f} mm at {worst[0]} (wall {worst[2]:.2f})"
                      f"  {'ok' if ok else 'BELOW 0.20 mm FAB RULE'}")
                if not ok:
                    fails.append(f"{ref} {worst[0]} copper {worst[1]:.3f} mm from the slot "
                                 f"wall at {worst[2]:.2f} (fab rule >= 0.20 mm)")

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
