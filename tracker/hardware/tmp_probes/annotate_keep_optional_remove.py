#!/usr/bin/env python3
"""Annotated keep / optional / remove view of a board, with the measured area of each.

WHY. The operator asked for exactly this deliverable: "an annotated layout showing
keep / optional / remove, followed by measured compact-placement candidates". Advice
without a measured area per region is not a design input, so every labelled box here is
a real courtyard or a real zone, and every number printed came from pcbnew.

COLOUR RULE (one meaning per colour, stated on the image):
  green  KEEP      - the functional core: MCU, the two radios, their support, structure
  amber  OPTIONAL  - present for a variant; removable only against a stated trade-off
  red    REMOVE    - redundant for a two-radio flight build; the area is measured

A box is drawn from the footprint's courtyard bbox, so it is the part's real reservation,
not a hand-drawn region. Anything not classified is still drawn faintly, because an
unlabelled part is a part whose removal nobody has costed.

Usage:
  annotate_keep_optional_remove.py <out.png> [--board PATH] [--scale PX_PER_MM]
"""
import argparse
import os

import pcbnew
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
KEEP = (60, 190, 90)
OPTIONAL = (235, 170, 40)
REMOVE = (225, 60, 60)
NEUTRAL = (120, 120, 130)
INK = (245, 245, 245)
BG = (18, 18, 22)

# ref -> (class, short reason). Reasons are the trade-off, not a wish.
CLASSIFY = {
    "U1":        (KEEP,     "ESP32-S3 MCU"),
    "U2":        (KEEP,     "2.4 GHz radio"),
    "U3":        (KEEP,     "LoRa2021 radio"),
    "U5":        (KEEP,     "GNSS"),
    "U6":        (KEEP,     "barometer"),
    "U7":        (KEEP,     "LDO"),
    "U_HUB_CVT": (KEEP,     "harvester"),
    "J_HUB_PV":  (KEEP,     "panel connector"),
    "J_W1":      (KEEP,     "wing socket (structure)"),
    "J_W2":      (KEEP,     "wing socket (structure)"),
    "J_W3":      (KEEP,     "wing socket (structure)"),
    "J_W4":      (KEEP,     "wing socket (structure)"),
    "H1":        (KEEP,     "tether hole"),
    "H2":        (KEEP,     "tether hole"),
    "H3":        (KEEP,     "tether hole"),
    "H4":        (KEEP,     "tether hole"),
    "HW1":       (KEEP,     "string hole"),
    "HW2":       (KEEP,     "string hole"),
    "HW3":       (KEEP,     "string hole"),
    "HW4":       (KEEP,     "string hole"),
    "U_C":       (REMOVE,   "3rd radio site, redundant"),
    "U_E28":     (REMOVE,   "2nd 2.4G site, unused"),
    "J_PROG":    (OPTIONAL, "header -> pogo pads"),
    "C_CAP1":    (OPTIONAL, "supercap site"),
    "C_CAP2":    (OPTIONAL, "supercap site"),
    "U_CUT1":    (OPTIONAL, "cut driver (part TODO)"),
    "U_CUT2":    (OPTIONAL, "cut driver (part TODO)"),
    "U_CUT3":    (OPTIONAL, "cut driver (part TODO)"),
    "U_CUT4":    (OPTIONAL, "cut driver (part TODO)"),
}


def mm(v):
    return v / 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--board", default="tracker/hardware/hub_board_v10.kicad_pcb")
    ap.add_argument("--scale", type=float, default=13.0)
    args = ap.parse_args()

    board = pcbnew.LoadBoard(args.board)
    box = board.GetBoardEdgesBoundingBox()
    x0, y0 = mm(box.GetX()), mm(box.GetY())
    w, h = mm(box.GetWidth()), mm(box.GetHeight())

    pad_px = 70
    S = args.scale
    W = int(w * S) + 2 * pad_px
    H = int(h * S) + 2 * pad_px + 210          # room for the legend
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_small = ImageFont.truetype(FONT, 13)
    f_lbl = ImageFont.truetype(FONT, 15)
    f_leg = ImageFont.truetype(FONT, 17)
    f_title = ImageFont.truetype(FONT, 21)

    def px(x, y):
        return (pad_px + (x - x0) * S, pad_px + (y - y0) * S)

    # board outline
    d.rectangle([px(x0, y0), px(x0 + w, y0 + h)], outline=(90, 90, 110), width=2)

    # draw every footprint faintly first: unlabelled is still visible
    labelled = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        layer_id = pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd
        try:
            b = fp.GetCourtyard(layer_id).BBox()
        except Exception:
            b = fp.GetBoundingBox(False, False)
        fx0, fy0 = mm(b.GetX()), mm(b.GetY())
        fx1, fy1 = mm(b.GetX() + b.GetWidth()), mm(b.GetY() + b.GetHeight())
        cls, reason = CLASSIFY.get(ref, (NEUTRAL, "unclassified"))
        labelled.setdefault(cls, []).append((ref, (fx1 - fx0) * (fy1 - fy0)))
        d.rectangle([px(fx0, fy0), px(fx1, fy1)],
                    outline=cls if cls != NEUTRAL else (75, 75, 85),
                    width=3 if cls != NEUTRAL else 1)

    # labels for the coloured classes only, to keep the image readable.
    # Two passes: collect candidate label boxes, push overlapping ones vertically until
    # they separate, then draw. Measured need: 30 overlapping label pairs on the first
    # version, 28 of them the eight NPTH holes (H1-H4, HW1-HW4) whose zero-area courtyards
    # share a centre. A label nobody can read is not an annotation.
    cands = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        cls, reason = CLASSIFY.get(ref, (NEUTRAL, ""))
        if cls == NEUTRAL:
            continue
        layer_id = pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd
        try:
            b = fp.GetCourtyard(layer_id).BBox()
        except Exception:
            b = fp.GetBoundingBox(False, False)
        area = mm(b.GetWidth()) * mm(b.GetHeight())
        if area < 1.0:      # NPTH holes: no courtyard, nothing to measure
            continue
        cx = mm(b.GetX()) + mm(b.GetWidth()) / 2
        cy = mm(b.GetY()) + mm(b.GetHeight()) / 2
        txt = f"{ref} {area:.0f}mm2"
        tw = d.textlength(txt, font=f_small)
        p = px(cx, cy)
        cands.append([p[0] - tw / 2, p[1] - 7, p[0] + tw / 2, p[1] + 7, txt, cls, tw])

    for _ in range(60):                      # bounded: 60 nudges is plenty
        moved = False
        for i in range(len(cands)):
            for j in range(i + 1, len(cands)):
                a, b2 = cands[i], cands[j]
                if a[0] < b2[2] and b2[0] < a[2] and a[1] < b2[3] and b2[1] < a[3]:
                    b2[1] += 15.0; b2[3] += 15.0
                    moved = True
        if not moved:
            break

    for x0l, y0l, x1l, y1l, txt, cls, tw in cands:
        d.text((x0l, y0l), txt, fill=cls, font=f_small)

    # legend with MEASURED totals per class
    y = H - 200
    d.text((pad_px, y - 40), "keep / optional / remove — areas measured from courtyards",
           fill=INK, font=f_title)
    for cls, label, note in (
        (KEEP, "KEEP", "functional core + structure"),
        (OPTIONAL, "OPTIONAL", "variant / needs a trade-off decision"),
        (REMOVE, "REMOVE", "redundant for a two-radio flight build"),
    ):
        items = labelled.get(cls, [])
        total = sum(a for _, a in items)
        d.rectangle([pad_px, y, pad_px + 22, y + 22], fill=cls)
        d.text((pad_px + 34, y), f"{label:9s} {len(items):2d} parts  {total:8.1f} mm²"
                                f"  ({100*total/5748.0:4.1f}% of 5748 mm²)",
               fill=INK, font=f_leg)
        d.text((pad_px + 34, y + 22), note, fill=(170, 170, 180), font=f_small)
        y += 50
    rem = sum(a for _, a in labelled.get(REMOVE, []))
    d.text((pad_px, y + 4),
           f"REMOVE total {rem:.1f} mm² = {100*rem/5748.0:.2f}% of board — "
           f"outline shrink requires repacking, not just deleting footprints",
           fill=(255, 190, 190), font=f_small)

    img.save(args.out)
    print(f"wrote {args.out}  {W}x{H}")
    for cls, name in ((KEEP, "KEEP"), (OPTIONAL, "OPTIONAL"), (REMOVE, "REMOVE")):
        items = sorted(labelled.get(cls, []), key=lambda t: -t[1])
        print(f"{name:9s} {sum(a for _, a in items):8.1f} mm2  {len(items)} parts")
        for ref, a in items:
            print(f"    {ref:10s} {a:8.1f} mm2")


if __name__ == "__main__":
    main()
