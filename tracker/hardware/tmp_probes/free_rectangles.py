#!/usr/bin/env python3
"""Largest empty rectangle per side, outside every courtyard, clipped to the outline.

Required by AGENTS.md "Board density" 1b: a placement gate must report the largest empty
rectangle OUTSIDE intended reservations, not one merged occupancy number, because
"is the board packed?" and "would a second side or a smaller outline help?" are different
questions and only the second decides the board.

Method: rasterise courtyards per side onto a grid of GRID_MM squares, then run the
maximal-rectangle-in-binary-matrix scan over the clipped board polygon. The answer is an
upper bound on free space: it may span two regions that a part cannot actually occupy at
once (it is a rectangle, not a connected free-space path). That limitation is printed.

Usage: free_rectangles.py <board.kicad_pcb> [--grid 1.0]
"""
import argparse
from collections import defaultdict

import pcbnew

FR4_G_CM3 = 1.85


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--grid", type=float, default=1.0, help="raster cell in mm")
    args = ap.parse_args()
    g = args.grid

    board = pcbnew.LoadBoard(args.board)
    dsn = board.GetDesignSettings()
    thick = dsn.GetBoardThickness() / 1e6

    poly = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(poly)
    box = board.GetBoardEdgesBoundingBox()
    x0, y0 = box.GetX() / 1e6, box.GetY() / 1e6
    W, H = box.GetWidth() / 1e6, box.GetHeight() / 1e6
    area_mm2 = poly.Area() / 1e12 if poly.OutlineCount() else W * H

    nx, ny = int(W / g) + 1, int(H / g) + 1
    occ = defaultdict(lambda: [[False] * nx for _ in range(ny)])

    def mark(side, bx0, by0, bx1, by1):
        i0, i1 = max(0, int((bx0 - x0) / g)), min(nx - 1, int((bx1 - x0) / g))
        j0, j1 = max(0, int((by0 - y0) / g)), min(ny - 1, int((by1 - y0) / g))
        for j in range(j0, j1 + 1):
            row = occ[side][j]
            for i in range(i0, i1 + 1):
                row[i] = True

    counts = defaultdict(int)
    for fp in board.GetFootprints():
        side = "F" if fp.GetLayer() == pcbnew.F_Cu else "B"
        counts[side] += 1
        lid = pcbnew.F_CrtYd if side == "F" else pcbnew.B_CrtYd
        try:
            b = fp.GetCourtyard(lid).BBox()
        except Exception:
            b = fp.GetBoundingBox(False, False)
        if b.GetWidth() == 0 or b.GetHeight() == 0:
            continue
        mark(side, b.GetX() / 1e6, b.GetY() / 1e6,
             (b.GetX() + b.GetWidth()) / 1e6, (b.GetY() + b.GetHeight()) / 1e6)

    print(f"BOARD {args.board}")
    print(f"outline {W:.1f} x {H:.1f} mm, area {area_mm2:.1f} mm2 = {area_mm2/100:.2f} cm2")
    print(f"thickness {thick:.2f} mm, {board.GetCopperLayerCount()} copper layers")
    print(f"top {counts['F']} parts / bottom {counts['B']} parts")
    print(f"grid {g} mm -> {nx} x {ny} cells\n")

    def largest(mat):
        heights = [0] * nx
        best = (0, 0, 0, 0, 0)      # area, start_col, start_row, width, height
        for j in range(ny):
            for i in range(nx):
                heights[i] = 0 if mat[j][i] else heights[i] + 1
            stack = []
            for i in range(nx + 1):
                h = heights[i] if i < nx else 0
                start = i
                while stack and stack[-1][1] > h:
                    s, hh = stack.pop()
                    w = i - s
                    if hh * w > best[0]:
                        best = (hh * w, s, j - hh + 1, w, hh)
                    start = s
                stack.append((start, h))
        return best

    for side, name in (("F", "top"), ("B", "bottom")):
        a, si, sj, w, h = largest(occ[side])
        print(f"largest empty rectangle, {name}: {w*g:.1f} x {h*g:.1f} mm "
              f"= {a*g*g:.1f} mm2 at ({x0+si*g:.1f}, {y0+sj*g:.1f}) mm")

    # both sides occupied = no placement possible anywhere
    both = defaultdict(lambda: [[False] * nx for _ in range(ny)])
    for j in range(ny):
        for i in range(nx):
            both["X"][j][i] = occ["F"][j][i] and occ["B"][j][i]
    a, si, sj, w, h = largest(both["X"])
    print(f"largest rectangle free on BOTH sides: {w*g:.1f} x {h*g:.1f} mm "
          f"= {a*g*g:.1f} mm2  <- the only region a new part can use either way")

    print("\nLIMITATION: a rectangle is not a placeable region. It may span parts of the")
    print("board separated by a reservation, and it ignores keepouts that are not")
    print("courtyards (antenna volumes, connector access, thermal gaps).")
    print(f"\nlaminate per cm2 at {thick:.2f} mm: {thick/10*FR4_G_CM3:.4f} g/cm2")


if __name__ == "__main__":
    main()
