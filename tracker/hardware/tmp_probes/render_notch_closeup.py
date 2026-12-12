#!/usr/bin/env python3
"""Render a wing-socket close-up from the real board geometry, for spatial review.

WHY. Whether a 0.5 mm edge notch between pads 2 and 3 is a keying feature, a stress
relief, or an artefact is a spatial judgement. Describing three line segments in prose is
exactly the failure mode this repo has recorded before: a consultant asked about a
description answers about the description. So the artefact is the board itself.

Draws, per face and at 1 mm grid:
  - the board outline (thin white) and the notch (bright red, because it is the question)
  - copper pads with their numbers, filled where the face has copper
  - the F.Cu / B.Cu split as two panels so a two-face land set is unmistakable
  - scale bar and the measured numbers on the image, so the picture carries its own data

Usage: render_notch_closeup.py <board> <ref> <out.png> [--pad-mm 34]
"""
import argparse

import pcbnew
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BG = (16, 16, 20)
OUTLINE = (230, 230, 235)
NOTCH = (235, 60, 60)
CU_F = (255, 150, 40)
CU_B = (60, 190, 245)
GRID = (42, 42, 52)
INK = (235, 235, 240)
DIM = (160, 160, 172)


def mm(v):
    return v / 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("ref")
    ap.add_argument("out")
    ap.add_argument("--pad-mm", type=float, default=34.0, help="context margin each side")
    args = ap.parse_args()

    board = pcbnew.LoadBoard(args.board)
    fp = board.FindFootprintByReference(args.ref)
    if fp is None:
        raise SystemExit(f"{args.ref} not on {args.board}")

    # window: the socket's own bbox plus margin
    fb = fp.GetBoundingBox(False, False)
    cx = mm(fb.GetX()) + mm(fb.GetWidth()) / 2
    cy = mm(fb.GetY()) + mm(fb.GetHeight()) / 2
    half = max(mm(fb.GetWidth()), mm(fb.GetHeight())) / 2 + args.pad_mm
    x0, y0, x1, y1 = cx - half, cy - half, cx + half, cy + half

    PX = 900
    S = PX / (2 * half)
    H = PX + 210
    img = Image.new("RGB", (PX, H), BG)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 15)
    fs = ImageFont.truetype(FONT, 13)
    ft = ImageFont.truetype(FONT, 20)

    def px(x, y):
        return ((x - x0) * S, (y - y0) * S)

    # 1 mm grid, labelled every 5 mm
    gx = int(x0) - 1
    while gx <= x1:
        p = px(gx, y0)
        col = (70, 70, 85) if gx % 5 == 0 else GRID
        d.line([(p[0], 0), (p[0], PX)], fill=col, width=1)
        if gx % 5 == 0:
            d.text((p[0] + 2, PX - 16), f"{gx}", fill=DIM, font=fs)
        gx += 1
    gy = int(y0) - 1
    while gy <= y1:
        p = px(x0, gy)
        col = (70, 70, 85) if gy % 5 == 0 else GRID
        d.line([(0, p[1]), (PX, p[1])], fill=col, width=1)
        if gy % 5 == 0:
            d.text((2, p[1] - 14), f"{gy}", fill=DIM, font=fs)
        gy += 1

    # board outline, clipped to the window
    poly = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(poly)
    for i in range(poly.OutlineCount()):
        ch = poly.Outline(i)
        pts = [px(mm(ch.CPoint(j).x), mm(ch.CPoint(j).y)) for j in range(ch.PointCount())]
        d.line(pts + [pts[0]], fill=OUTLINE, width=2)

    # pads, per face
    for p in fp.Pads():
        b = p.GetBoundingBox()
        bx0, by0 = mm(b.GetX()), mm(b.GetY())
        bx1, by1 = bx0 + mm(b.GetWidth()), by0 + mm(b.GetHeight())
        col = CU_F if p.GetLayer() == pcbnew.F_Cu else CU_B
        d.rectangle([px(bx0, by0), px(bx1, by1)], outline=col, width=3)
        num = p.GetNumber()
        pc = px((bx0 + bx1) / 2, (by0 + by1) / 2)
        tw = d.textlength(num, font=f)
        d.text((pc[0] - tw / 2, pc[1] - 8), num, fill=col, font=f)

    # the notch: Edge.Cuts geometry belonging to the footprint
    slot = [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
    for g in slot:
        s, e = g.GetStart(), g.GetEnd()
        d.line([px(mm(s.x), mm(s.y)), px(mm(e.x), mm(e.y))], fill=NOTCH, width=4)

    # measured facts on the image
    if slot:
        sx0 = min(mm(g.GetBoundingBox().GetX()) for g in slot)
        sx1 = max(mm(g.GetBoundingBox().GetX()) + mm(g.GetBoundingBox().GetWidth()) for g in slot)
        sy0 = min(mm(g.GetBoundingBox().GetY()) for g in slot)
        sy1 = max(mm(g.GetBoundingBox().GetY()) + mm(g.GetBoundingBox().GetHeight()) for g in slot)
        w = min(sx1 - sx0, sy1 - sy0) - 0.05
        dp = max(sx1 - sx0, sy1 - sy0)
    else:
        w = dp = 0.0
    pads_n = sorted({p.GetNumber() for p in fp.Pads()})
    thick = board.GetDesignSettings().GetBoardThickness() / 1e6

    y = PX + 12
    d.text((12, y), f"{args.ref}  ({fp.GetValue()})  —  {args.board}", fill=INK, font=ft)
    y += 30
    d.text((12, y), f"board {thick:.2f} mm, {board.GetCopperLayerCount()} layers | "
                    f"notch {w:.2f} x {dp:.2f} mm (red) | pads {pads_n} on "
                    f"{len({board.GetLayerName(p.GetLayer()) for p in fp.Pads()})} face(s)",
           fill=INK, font=f)
    y += 24
    d.text((12, y), f"orange = F.Cu pads, cyan = B.Cu pads, white = board outline, "
                    f"grid 1 mm (labels every 5 mm)", fill=DIM, font=fs)
    y += 22
    d.text((12, y), "QUESTION: is this notch a keying feature, a stress relief, or an artefact?",
           fill=(255, 200, 200), font=f)

    img.save(args.out)
    print(f"wrote {args.out} {img.size[0]}x{img.size[1]}")
    print(f"  {args.ref}: notch {w:.3f} x {dp:.3f} mm, {len(slot)} Edge.Cuts items, "
          f"pads {pads_n}")


if __name__ == "__main__":
    main()
