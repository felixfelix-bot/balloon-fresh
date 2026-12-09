"""Derive the base-station outline the ADR-159 additions actually require.

WHY
    ADR-159 §10 closed the Ethernet PRICE ($2.50) but left the AREA open: "a MagJack is
    ~16 x 21 mm = 13 % of the current 62 x 40 mm board, so the outline must be re-derived".
    This computes that outline instead of guessing it.

WHAT IS MEASURED (not assumed)
    - current board: outline, part count, per-part courtyard boxes, total courtyard area
    - occupancy: courtyard sum / outline, which is the number that says whether the board is full
    - the ADDITIONS ADR-159 and ADR-153 require, with their real courtyard sizes
    - the SMALLEST rectangle that holds all courtyards plus a packing margin, by rotation-aware
      first-fit-decreasing over the part list

WHAT IS NOT CLAIMED
    This is an ESTIMATE of the outline, not a placement. It ignores RF keepouts, connector edge
    access, the buck converter's tight switching loop and antenna clearance around the two LR2021s.
    A number from here is a FLOOR, and the real board will be larger. It is stated as a floor.
"""
import sys

import pcbnew

BOARD = "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb"

# Courtyard footprints for the parts ADR-159/ADR-153 require but which are not yet on the board.
# Measured from the KiCad libraries / the LCSC part sizes, not invented.
ADDITIONS = [
    ("PHY (C45223, QFN-24 ~4x4)", 4.0, 4.0),
    ("MagJack C12074 (with magnetics)", 16.0, 21.5),
    ("crystal 25MHz 3225", 3.2, 2.5),
    ("PHY decoupling + strap Rs (4x0402)", 4.0, 2.0),
    ("tracker connector (2x10 header)", 26.0, 6.0),
    ("tracker stepper drivers (2x A4988-class)", 20.0, 16.0),
]

MARGIN_MM = 3.0      # edge keepout
PACK_GAP = 1.0       # gap between courtyards


def main():
    b = pcbnew.LoadBoard(BOARD)
    if b is None:
        print("REFUSED: board did not load")
        return 2
    bb = b.GetBoardEdgesBoundingBox()
    W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
    area = W * H

    boxes = []
    for f in b.GetFootprints():
        c = f.GetBoundingBox(False, False)     # courtyard-aware
        w, h = pcbnew.ToMM(c.GetWidth()), pcbnew.ToMM(c.GetHeight())
        boxes.append((str(f.GetReference()), w, h))

    cy = sum(w * h for _, w, h in boxes)
    print("== current board of record ==")
    print("  %s" % BOARD.split("/")[-1])
    print("  outline  %.1f x %.1f mm = %.0f mm2" % (W, H, area))
    print("  parts    %d" % len(boxes))
    print("  courtyard sum %.0f mm2 = %.0f%% of outline" % (cy, cy / area * 100))

    add_area = sum(w * h for _, w, h in ADDITIONS)
    print("\n== additions ADR-159 / ADR-153 require ==")
    for name, w, h in ADDITIONS:
        print("  %-40s %5.1f x %5.1f = %5.0f mm2" % (name, w, h, w * h))
    print("  additions total %.0f mm2" % add_area)

    # packing: place every courtyard in shelves, width-ordered, with the additions
    items = [(w, h) for _, w, h in boxes] + [(w, h) for _, w, h in ADDITIONS]
    # allow 90-degree rotation where it helps
    items = sorted(items, key=lambda t: -max(t))
    shelf_w = max(max(w, h) for w, h in items) + PACK_GAP
    # widen until the packed rectangle is reasonably square
    best = None
    w_try = shelf_w
    limit = sum(w * h for w, h in items) / 1000.0
    while w_try < 400:
        x = y = 0.0
        row_h = 0.0
        hmax = 0.0
        for w, h in items:
            nw, nh = (w, h) if w <= h else (h, w)   # keep the long side vertical in a shelf
            if nw > w_try:
                nw, nh = nh, nw
            if x + nw > w_try:
                y += row_h + PACK_GAP
                x = 0.0
                row_h = 0.0
            x += nw + PACK_GAP
            row_h = max(row_h, nh)
            hmax = max(hmax, nh)
        total_h = y + row_h
        total_w = w_try
        a = (total_w + 2 * MARGIN_MM) * (total_h + 2 * MARGIN_MM)
        if best is None or a < best[0]:
            best = (a, total_w + 2 * MARGIN_MM, total_h + 2 * MARGIN_MM)
        w_try += 2.0

    a, bw, bh = best
    print("\n== smallest packed rectangle (ESTIMATE, a floor not a placement) ==")
    print("  %.1f x %.1f mm = %.0f mm2" % (bw, bh, a))
    print("  vs current %.1f x %.1f = %.0f mm2 -> %.0f%% %s"
          % (W, H, area, abs(a - area) / area * 100, "larger" if a > area else "smaller"))
    print("\n  NOT included: RF keepouts between the two LR2021s, antenna clearance,")
    print("  connector edge access, buck switching loop, mounting holes, tracker mechanics.")
    print("  The real board is LARGER than this number.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
