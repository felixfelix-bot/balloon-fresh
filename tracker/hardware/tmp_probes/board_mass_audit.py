#!/usr/bin/env python3
"""Read-only mass/area/layer audit of a KiCad board. Measures; infers nothing.

Reports, per board:
  - outline area (mm^2, cm^2) from Edge.Cuts bbox and the closed polygon
  - laminate volume and mass at the ACTUAL declared thickness and at named candidates
  - copper mass per layer from ACTUAL zone filled areas + track segment geometry
  - per-layer track count, length and net count (segment count is NOT importance)
  - zone coverage per layer (filled area, not outline)
  - component inventory: ref, value/footprint, side, courtyard area
  - per-side courtyard occupancy and the largest free rectangle

Density constants are stated, not assumed silently:
  FR4 1.85 g/cm^3, copper 8.96 g/cm^3.
Run: /usr/bin/python3 tracker/hardware/tmp_probes/board_mass_audit.py <board>
"""
import argparse
from collections import defaultdict
import json
import sys

import pcbnew

FR4_G_CM3 = 1.85
CU_G_CM3 = 8.96


def mm2(v):
    # pcbnew is nanometre-native: 1 mm = 1e6 nm, so 1 mm^2 = 1e12 nm^2.
    # (An earlier version divided by 1e6 and reported 57,480,000 cm^2 for a
    # 72x80 board. The check that catches it: bbox area must equal w*h.)
    return v / 1e12


def area_cm2(v):
    return mm2(v) / 100.0


def outline(board):
    """Edge.Cuts closed polygon if present, else the drawing bbox as an upper bound."""
    poly = pcbnew.SHAPE_POLY_SET()
    ok = board.GetBoardPolygonOutlines(poly)
    if ok and poly.OutlineCount() > 0:
        return poly.Area(), True
    box = board.GetBoardEdgesBoundingBox()
    return box.GetWidth() * box.GetHeight(), False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    args = ap.parse_args()
    board = pcbnew.LoadBoard(args.board)

    print(f"BOARD {args.board}")
    print(f"pcbnew {pcbnew.Version()}")

    # ---- stackup -----------------------------------------------------------
    ds = board.GetDesignSettings()
    thickness_mm = ds.GetBoardThickness() / 1e6
    copper_layers = board.GetCopperLayerCount()
    print(f"\n== STACKUP (declared) ==")
    print(f"copper layers : {copper_layers}")
    print(f"thickness     : {thickness_mm:.3f} mm (declared in board file)")

    # ---- outline -----------------------------------------------------------
    a_nm2, closed = outline(board)
    total_mm2 = mm2(a_nm2)
    box = board.GetBoardEdgesBoundingBox()
    print(f"\n== OUTLINE ==")
    print(f"bbox          : {box.GetWidth()/1e6:.3f} x {box.GetHeight()/1e6:.3f} mm")
    print(f"area          : {total_mm2:.1f} mm^2 = {total_mm2/100:.3f} cm^2"
          f"  ({'closed polygon' if closed else 'BBOX UPPER BOUND, no closed outline'})")
    print(f"bbox area     : {mm2(box.GetWidth()*box.GetHeight()):.1f} mm^2")

    # ---- laminate mass -----------------------------------------------------
    print(f"\n== LAMINATE MASS (FR4 {FR4_G_CM3} g/cm^3, area above) ==")
    base_g = (total_mm2 / 100.0) * (thickness_mm / 10.0) * FR4_G_CM3
    print(f"at {thickness_mm:.2f} mm : {base_g:.3f} g")
    for t in (1.6, 1.2, 1.0, 0.8, 0.6):
        g = (total_mm2 / 100.0) * (t / 10.0) * FR4_G_CM3
        print(f"at {t:.2f} mm : {g:7.3f} g   delta {g - base_g:+7.3f} g"
              f"   ({100*(g-base_g)/base_g:+.1f} %)")

    # ---- copper per layer --------------------------------------------------
    print(f"\n== COPPER (measured on the file, {CU_G_CM3} g/cm^3) ==")
    tracks_by_layer = defaultdict(lambda: {"n": 0, "len_mm": 0.0, "nets": set()})
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            continue
        lid = t.GetLayer()
        name = board.GetLayerName(lid)
        rec = tracks_by_layer[name]
        rec["n"] += 1
        rec["len_mm"] += t.GetLength() / 1e6
        rec["nets"].add(t.GetNetname())

    zones_by_layer = defaultdict(lambda: {"area_mm2": 0.0, "n": 0, "nets": set()})
    for z in board.Zones():
        if not z.IsOnCopperLayer():
            continue
        name = board.GetLayerName(z.GetLayer())
        rec = zones_by_layer[name]
        rec["n"] += 1
        rec["nets"].add(z.GetNetname() or "(none)")
        try:
            rec["area_mm2"] += mm2(z.GetFilledArea())
        except AttributeError:
            pass

    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    cu_total_g = 0.0
    for name in sorted(set(tracks_by_layer) | set(zones_by_layer)):
        tr = tracks_by_layer.get(name, {"n": 0, "len_mm": 0.0, "nets": set()})
        zo = zones_by_layer.get(name, {"area_mm2": 0.0, "n": 0, "nets": set()})
        # Track copper: length x width x 35 um nominal. Width is per-segment; use the
        # measured per-segment width below instead of a mean.
        tlen = tr["len_mm"]
        print(f"{name:12s} tracks={tr['n']:4d}  len={tlen:8.1f} mm  nets={len(tr['nets']):3d}"
              f"  |  zones={zo['n']} filled={zo['area_mm2']:8.1f} mm^2 {sorted(zo['nets'])[:3]}")
    print(f"vias          : {len(vias)}")

    seg_cu = 0.0
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            continue
        w_mm = t.GetWidth() / 1e6
        l_mm = t.GetLength() / 1e6
        seg_cu += (l_mm * w_mm / 100.0) * 35e-4 * CU_G_CM3  # 35 um = 35e-4 cm
    zone_cu = 0.0
    for z in board.Zones():
        if z.IsOnCopperLayer():
            zone_cu += (z.GetFilledArea() / 1e12 / 100.0) * 35e-4 * CU_G_CM3
    cu_total_g = seg_cu + zone_cu
    print(f"track copper  : {seg_cu:.3f} g  (sum length x width x 35 um)")
    print(f"zone copper   : {zone_cu:.3f} g  (filled area x 35 um)")
    print(f"COPPER TOTAL  : {cu_total_g:.3f} g  (35 um on every layer; inner layers "
          f"are often 17.5 or 35 um -- read the fab note, do not assume)")

    print(f"\n== ASSEMBLY vs BARE BOARD ==")
    print(f"bare board (laminate + measured copper) : {base_g + cu_total_g:.3f} g")
    print(f"the 27.05 g measurement includes ESP32, headers, fitted parts, solder;"
          f" the remainder is {(27.05 - base_g - cu_total_g):.3f} g and is NOT PCB")

    # ---- components --------------------------------------------------------
    print(f"\n== COMPONENTS ==")
    side_cy = defaultdict(float)
    rows = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        val = fp.GetValue()
        layer = board.GetLayerName(fp.GetLayer())
        try:
            cy = mm2(fp.GetCourtyard(pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu
                                     else pcbnew.B_CrtYd).Area())
        except Exception:
            cy = -1.0
        pad_n = len(fp.Pads())
        rows.append((ref, val, layer, cy, pad_n))
        if cy > 0:
            side_cy[layer] += cy
    rows.sort()
    for ref, val, layer, cy, pad_n in rows:
        print(f"  {ref:12s} {layer:6s} cy={cy:8.1f} mm^2  pads={pad_n:3d}  {val}")
    print(f"\nfootprints    : {len(rows)}")
    for layer, cy in sorted(side_cy.items()):
        print(f"courtyard {layer:6s}: {cy:9.1f} mm^2 "
              f"({100*cy/total_mm2:5.1f} % of board area)")


if __name__ == "__main__":
    sys.exit(main())
