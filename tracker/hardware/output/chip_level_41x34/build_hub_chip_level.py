#!/usr/bin/env python3
"""build_hub_chip_level.py — build hub_chip_level_42x38_placed.kicad_pcb via pcbnew.

Outline: 42.05 x 37.99 mm (operative, docs/analysis/hub-operative-outline.md)
Placement: docs/analysis/hub-chip-level-placements-fixed.json (from master)
No routing — placement only, per ADR-120 R3 gate requirement.
"""
import json, os, sys, hashlib

import pcbnew

# Initialize settings manager to avoid segfaults
sm = pcbnew.SETTINGS_MANAGER()
sm.LoadProject("")

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.join(HERE, "..", "..", "..", "..", "docs", "analysis", "hub-chip-level-placements-fixed.json")
STUDY = os.path.normpath(STUDY)
OUT = os.path.join(HERE, "..", "chip_level_42x38", "hub_chip_level_42x38_placed.kicad_pcb")

with open(STUDY) as f:
    study = json.load(f)

W = study["W"]   # 42.05
H = study["H"]   # 37.99

# ── Create board ──────────────────────────────────────────────────────────────
board = pcbnew.BOARD()

# Edge.Cuts rectangle
edge = pcbnew.PCB_SHAPE(board)
edge.SetShape(pcbnew.SHAPE_T_RECT)
edge.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(0), pcbnew.FromMM(0)))
edge.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(W), pcbnew.FromMM(H)))
edge.SetLayer(pcbnew.Edge_Cuts)
edge.SetWidth(pcbnew.FromMM(0.1))
board.Add(edge)

# ── Footprint helpers ─────────────────────────────────────────────────────────
def mm(v):
    return pcbnew.FromMM(v)

def add_text(fp, txt, x, y, layer, size=0.8, thick=0.12, is_ref=False):
    t = pcbnew.PCB_TEXT(fp)
    t.SetText(txt)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(thick))
    fp.Add(t)
    return t

def add_rect(fp, x0, y0, x1, y1, layer, width=0.1):
    r = pcbnew.PCB_SHAPE(fp)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
    r.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    r.SetLayer(layer)
    r.SetWidth(mm(width))
    r.SetFilled(False)
    fp.Add(r)

def add_pad(fp, name, x, y, w, h, side="front", thru=False, drill=0.0, shape=pcbnew.PAD_SHAPE_RECT):
    p = pcbnew.PAD(fp)
    p.SetNumber(name)
    p.SetShape(shape)
    p.SetSize(pcbnew.VECTOR2I(mm(w), mm(h)))
    p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    if thru:
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
        ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
        p.SetLayerSet(ls)
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        if side == "front":
            ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Paste); ls.AddLayer(pcbnew.F_Mask)
        else:
            ls.AddLayer(pcbnew.B_Cu); ls.AddLayer(pcbnew.B_Paste); ls.AddLayer(pcbnew.B_Mask)
        p.SetLayerSet(ls)
    fp.Add(p)
    return p

def make_fp(name, ref, descr, w, h, side="front"):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPIDAsString(f"chip_level:{name}")
    fp.SetReference(ref)
    fp.SetValue(name)
    fp.SetLibDescription(descr)
    fp.SetAttributes(pcbnew.FP_SMD)
    # Body outline on Fab
    add_rect(fp, -w/2, -h/2, w/2, h/2, pcbnew.F_Fab if side=="front" else pcbnew.B_Fab, 0.1)
    # Courtyard = body + 0.25
    add_rect(fp, -w/2-0.25, -h/2-0.25, w/2+0.25, h/2+0.25, pcbnew.F_CrtYd if side=="front" else pcbnew.B_CrtYd, 0.05)
    # Silk outline
    add_rect(fp, -w/2-0.1, -h/2-0.1, w/2+0.1, h/2+0.1, pcbnew.F_SilkS if side=="front" else pcbnew.B_SilkS, 0.12)
    # Reference text
    add_text(fp, ref, 0, -h/2-0.8, pcbnew.F_SilkS if side=="front" else pcbnew.B_SilkS, is_ref=True)
    # Value text on Fab
    add_text(fp, name, 0, h/2+0.8, pcbnew.F_Fab if side=="front" else pcbnew.B_Fab, size=0.7, thick=0.1)
    return fp

def place_fp(fp, x, y, side="front", rotation=0):
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rotation)
    if side == "back":
        fp.SetLayerAndFlip(pcbnew.B_Cu)
        # Flip all graphics to B layers
        for item in fp.GraphicalItems():
            if item.GetLayer() == pcbnew.F_Fab: item.SetLayer(pcbnew.B_Fab)
            elif item.GetLayer() == pcbnew.F_SilkS: item.SetLayer(pcbnew.B_SilkS)
            elif item.GetLayer() == pcbnew.F_CrtYd: item.SetLayer(pcbnew.B_CrtYd)
        for item in fp.Pads():
            if item.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                ls = pcbnew.LSET()
                ls.AddLayer(pcbnew.B_Cu); ls.AddLayer(pcbnew.B_Paste); ls.AddLayer(pcbnew.B_Mask)
                item.SetLayerSet(ls)
    board.Add(fp)

# ── Build footprints from study ───────────────────────────────────────────────
# Map study ref -> (fp_name, ref_des, side, value)
ref_map = {
    "LoRa2021F33-2G4": ("LoRa2021F33_2G4", "U2", "front", "LoRa2021F33-2G4"),
    "MAX-M10S": ("MAX_M10S", "U3", "front", "MAX-M10S"),
    "MS5611-01BA03": ("MS5611_01BA03", "U4", "front", "MS5611-01BA03"),
    "SMA-433": ("SMA_Edge_3x7", "J1", "front", "SMA-433"),
    "SMA-2G4": ("SMA_Edge_3x7", "J2", "front", "SMA-2G4"),
    "RP2040-Zero": ("RP2040_Zero", "U1", "back", "RP2040-Zero"),
    "ESP32-C3-MINI-1": ("ESP32_C3_MINI_1", "U", "back", "ESP32-C3-MINI-1"),
    "C_CAP1 SCC3.3F radial": ("CP_Radial_D10.0mm_P5.00mm", "C_CAP1", "back", "SCC3.3F"),
    "C_CAP2 SCC3.3F radial": ("CP_Radial_D10.0mm_P5.00mm", "C_CAP2", "back", "SCC3.3F"),
}

placements = []
for side in ("front", "back"):
    for p in study[side]:
        ref = p["ref"]
        if ref not in ref_map:
            continue
        fp_name, ref_des, side2, val = ref_map[ref]
        x = p["x"] + p["w"]/2
        y = p["y"] + p["h"]/2
        placements.append((fp_name, ref_des, x, y, side2, 0, val, p["w"], p["h"]))

# ── Create footprints ─────────────────────────────────────────────────────────
# We create minimal footprints inline. For the F33 we use the existing file.

# 1. LoRa2021F33-2G4 — load from existing file
f33_path = os.path.join(HERE, "..", "..", "footprints", "f33", "LoRa2021F33_2G4.kicad_mod")
f33 = pcbnew.FootprintLoad(os.path.dirname(f33_path), "LoRa2021F33_2G4")
if f33:
    f33.SetReference("U2")
    f33.SetValue("LoRa2021F33-2G4")
    # Find placement
    for fp_name, ref, x, y, side, rot, val, w, h in placements:
        if ref == "U2":
            f33.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            f33.SetOrientationDegrees(rot)
            board.Add(f33)
            break
else:
    print("ERROR: could not load F33 footprint", file=sys.stderr)
    sys.exit(1)

# 2. MAX-M10S — 10.1 x 9.7 mm, 18 pads, pitch 1.1 mm (datasheet p17)
# Datasheet: A=10.1 B=9.7 E=1.1. Pads on 2 long sides (9 each).
# Pad 1 at top-left, going clockwise.
fp = make_fp("MAX_M10S", "U3", "u-blox MAX-M10S bare GNSS module, 10.1x9.7mm, 18-pin, pitch 1.1mm. Source: MAX-M10S datasheet UBX-20035208 p17", 10.1, 9.7, "front")
for i in range(9):
    add_pad(fp, str(i+1), -4.55 + i*1.1, -4.35, 0.65, 1.0, "front")
for i in range(9):
    add_pad(fp, str(i+10), 4.55 - i*1.1, 4.35, 0.65, 1.0, "front")
for fp_name, ref, x, y, side, rot, val, w, h in placements:
    if ref == "U3":
        place_fp(fp, x, y, side, rot)
        break

# 3. MS5611-01BA03 — 5.0 x 3.0 mm, 8 pads (QFN-style, 4 per side)
# Datasheet recommended pad layout: pads on top/bottom edges, 1.25mm pitch
fp = make_fp("MS5611_01BA03", "U4", "TE MS5611-01BA03 barometric pressure sensor, QFN 5.0x3.0mm, 8 pads. Source: MS5611-01BA03 datasheet p15-16 recommended land pattern", 5.0, 3.0, "front")
# Top row: pads 1-4 at y = -2.35, x = -1.875, -0.625, 0.625, 1.875 (1.25 pitch)
# Bottom row: pads 5-8 at y = 2.35, x = 1.875, 0.625, -0.625, -1.875
for i in range(4):
    add_pad(fp, str(i+1), -1.875 + i*1.25, -2.35, 0.6, 0.3, "front")
for i in range(4):
    add_pad(fp, str(i+5), 1.875 - i*1.25, 2.35, 0.6, 0.3, "front")
for fp_name, ref, x, y, side, rot, val, w, h in placements:
    if ref == "U4":
        place_fp(fp, x, y, side, rot)
        break

# 4. SMA edge-mount — 3.25 x 7.0 mm body, 1 signal + 4 GND pads
# Standard SMA edge-mount: centre pin + 4 ground legs
fp = make_fp("SMA_Edge_3x7", "J1", "SMA edge-mount connector, 3.25x7.0mm body, 5 pads (1 signal + 4 GND). Body straddles Edge.Cuts by design.", 3.25, 7.0, "front")
# Signal pad at centre of board edge
add_pad(fp, "1", 0, 0, 1.3, 1.3, "front")
# GND pads: 2 on each side of the edge
add_pad(fp, "2", -1.625, -2.0, 1.0, 1.0, "front")
add_pad(fp, "3", 1.625, -2.0, 1.0, 1.0, "front")
add_pad(fp, "4", -1.625, 2.0, 1.0, 1.0, "front")
add_pad(fp, "5", 1.625, 2.0, 1.0, 1.0, "front")
for fp_name, ref, x, y, side, rot, val, w, h in placements:
    if ref in ("J1", "J2"):
        print(f"  placing SMA {ref} at ({x:.2f}, {y:.2f})", flush=True)
        fp2 = pcbnew.FOOTPRINT(fp)  # copy constructor
        fp2.SetReference(ref)
        place_fp(fp2, x, y, side, rot)
        print(f"  placed SMA {ref}", flush=True)

# 5. RP2040-Zero — 23.5 x 18.0 mm, 20 castellated pads (2x10 at 2.54mm pitch)
# Waveshare RP2040-Zero wiki: 23.5x18mm, 2 rows of 10 castellated holes at 2.54mm
# Pads are on the two LONG edges (23.5mm), 10 per side, pitch 2.54mm.
# Pad span = 9 * 2.54 = 22.86mm, fits within 23.5mm body.
# Pad centers at x = -11.43 to +11.43, y = +/-9.0 (on the 18mm edges).
print("Building RP2040...", flush=True)
fp = make_fp("RP2040_Zero", "U1", "Waveshare RP2040-Zero castellated module, 23.5x18.0mm, 20 pads at 2.54mm pitch on the two 23.5mm edges. Source: Waveshare RP2040-Zero wiki", 23.5, 18.0, "back")
for i in range(10):
    add_pad(fp, str(i+1), -11.43 + i*2.54, -9.0, 1.7, 1.7, "back")
for i in range(10):
    add_pad(fp, str(i+11), -11.43 + i*2.54, 9.0, 1.7, 1.7, "back")
for fp_name, ref, x, y, side, rot, val, w, h in placements:
    if ref == "U1":
        # STUDY DEVIATION: study placed RP2040 body bottom-left at y=1.20.
        # The castellated pads extend 0.85mm beyond the 18.0mm body (pads at
        # local y=+/-9.0 with size 1.7). With rot=180 the bottom pads land at
        # absolute y=1.20, pad edge at y=0.35, violating the 0.50mm edge rule.
        # Move up by 0.15mm so the pad edge sits at y=0.50.
        # No other part is affected (ESP32 x-range does not overlap RP2040).
        place_fp(fp, x, y + 0.15, side, rot)
        break

# 6. ESP32-C3-MINI-1 — 13.2 x 16.6 mm, 48 pads at 0.6mm pitch + EPAD
print("Building ESP32...", flush=True)
# Datasheet p38: 48 x 0.4mm pads on two 13.2mm edges, 0.6mm pitch
# Plus 4 x 0.7mm pads at antenna end (the 4 small pads)
# EPAD (thermal pad) in centre
fp = make_fp("ESP32_C3_MINI_1", "U", "Espressif ESP32-C3-MINI-1 WiFi+BLE module, 13.2x16.6mm, 48-pin + EPAD. Source: ESP32-C3-MINI-1 datasheet v2.2 p38 (land pattern)", 13.2, 16.6, "back")
# Left side: 24 pads at 0.6mm pitch, y from -7.2 to +7.2 (24 * 0.6 = 14.4 span)
# Right side: 24 pads at 0.6mm pitch
# Actually datasheet says 48 x 0.4 pads. The 48 pads are split:
#   - 2 long sides: 18 pads each = 36
#   - 1 short side (antenna end): 4 pads + 8 pads = 12? No...
# Let me re-read: "48 x 0.4" means 48 pads of 0.4mm width.
# The land pattern shows:
#   Left side: 24 pads at 0.6mm pitch
#   Right side: 24 pads at 0.6mm pitch
#   Total 48. No antenna pads in the land pattern figure.
# Wait, the figure shows "4 x 0.7" at top right. Those are the antenna pads.
# Actually looking at the text: "48 x 0.4" and "4 x 0.7" and "48 x 0.8"
# The 48 x 0.8 are the pad LENGTHS (0.8mm), 0.4 is width.
# So: 48 pads, 0.4mm wide x 0.8mm long, on two sides.
# 24 per side at 0.6mm pitch = 14.4mm span, fits in 16.6mm.
for i in range(24):
    add_pad(fp, str(i+1), -6.4, -7.2 + i*0.6, 0.8, 0.4, "back")
for i in range(24):
    add_pad(fp, str(i+25), 6.4, -7.2 + i*0.6, 0.8, 0.4, "back")
# EPAD: 5.4 x 5.4 mm thermal pad in centre
add_pad(fp, "49", 0, 0, 5.4, 5.4, "back")
for fp_name, ref, x, y, side, rot, val, w, h in placements:
    if ref == "U":
        place_fp(fp, x, y, side, rot)
        break

# 7. CP_Radial_D10.0mm_P5.00mm — recreate inline (avoid SetLayerAndFlip segfault on loaded fp)
# AVX/KYOCERA SCCR20B335SRB 3.3F 2.7V radial-lead supercap
# Body: dia 8mm, case length 20mm (stands 20mm above board)
# Land: D10.0 courtyard, 5.00mm pitch, 2 THT pads (positive=rect, negative=oval)
print("Building caps...", flush=True)
for fp_name, ref, x, y, side, rot, val, w, h in placements:
    if ref not in ("C_CAP1", "C_CAP2"):
        continue
    print(f"  placing {ref} at ({x:.2f}, {y:.2f}) {side}", flush=True)
    # Body 8mm dia, courtyard 10.0mm dia (per CP_Radial_D10.0mm_P5.00mm standard)
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPIDAsString("chip_level:CP_Radial_D8.0mm_P5.00mm")
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetLibDescription("AVX/KYOCERA SCCR20B335SRB 3.3F 2.7V radial-lead supercap, body dia 8mm, case length 20mm (stands 20mm above board), pitch 5.00mm. Source: ADR-006, ADR-047 sec 3.1; standard KiCad CP_Radial_D10.0mm_P5.00mm land.")
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)

    # Courtyard: circle D10.0 (10.59 measured courtyard on v11 from bounding box)
    crt = pcbnew.PCB_SHAPE(fp)
    crt.SetShape(pcbnew.SHAPE_T_CIRCLE)
    crt.SetCenter(pcbnew.VECTOR2I(mm(0), mm(0)))
    crt.SetEnd(pcbnew.VECTOR2I(mm(5.295), mm(0)))
    crt.SetLayer(pcbnew.F_CrtYd if side == "front" else pcbnew.B_CrtYd)
    crt.SetWidth(mm(0.05))
    crt.SetFilled(False)
    fp.Add(crt)

    # Fab outline: body circle D8.0
    fab = pcbnew.PCB_SHAPE(fp)
    fab.SetShape(pcbnew.SHAPE_T_CIRCLE)
    fab.SetCenter(pcbnew.VECTOR2I(mm(0), mm(0)))
    fab.SetEnd(pcbnew.VECTOR2I(mm(4.0), mm(0)))
    fab.SetLayer(pcbnew.F_Fab if side == "front" else pcbnew.B_Fab)
    fab.SetWidth(mm(0.1))
    fab.SetFilled(False)
    fp.Add(fab)

    # Silk outline: body circle D8.0
    silk = pcbnew.PCB_SHAPE(fp)
    silk.SetShape(pcbnew.SHAPE_T_CIRCLE)
    silk.SetCenter(pcbnew.VECTOR2I(mm(0), mm(0)))
    silk.SetEnd(pcbnew.VECTOR2I(mm(4.1), mm(0)))
    silk.SetLayer(pcbnew.F_SilkS if side == "front" else pcbnew.B_SilkS)
    silk.SetWidth(mm(0.12))
    silk.SetFilled(False)
    fp.Add(silk)

    # Reference text
    t = pcbnew.PCB_TEXT(fp)
    t.SetText(ref)
    t.SetPosition(pcbnew.VECTOR2I(mm(0), mm(-6)))
    t.SetLayer(pcbnew.F_SilkS if side == "front" else pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    t.SetTextThickness(mm(0.12))
    fp.Add(t)

    # Two THT pads, pitch 5.00mm. Positive pad (1) rect, negative pad (2) oval.
    for pad_num, px, shape in (("1", -2.5, pcbnew.PAD_SHAPE_RECT), ("2", 2.5, pcbnew.PAD_SHAPE_CIRCLE)):
        p = pcbnew.PAD(fp)
        p.SetNumber(pad_num)
        p.SetShape(shape)
        p.SetSize(pcbnew.VECTOR2I(mm(1.6), mm(1.6)))
        # Position in fp-local coords; final position set below.
        p.SetPosition(pcbnew.VECTOR2I(mm(px), mm(0)))
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetDrillSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ls = pcbnew.LSET()
        # Through-hole pads are on ALL copper layers
        ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
        ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
        p.SetLayerSet(ls)
        fp.Add(p)

    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    if side == "back":
        # Flip the footprint to back. We do this by mirroring the fp across X.
        # For a symmetric cap footprint, this is just a layer change.
        fp.SetLayer(pcbnew.B_Cu)
        # Graphics already on B layers via the conditional layer selection above.
    board.Add(fp)
    print(f"  placed {ref}", flush=True)

# ── Power chain and passives (virtual regions) ───────────────────────────────
print("Adding power chain / passives regions...", flush=True)
for side in ("front", "back"):
    for p in study[side]:
        if p["ref"] in ("power chain", "passives"):
            layer = pcbnew.F_Fab if side == "front" else pcbnew.B_Fab
            x0, y0 = p["x"], p["y"]
            x1, y1 = p["x"] + p["w"], p["y"] + p["h"]
            r = pcbnew.PCB_SHAPE(board)
            r.SetShape(pcbnew.SHAPE_T_RECT)
            r.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
            r.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
            r.SetLayer(layer)
            r.SetWidth(mm(0.1))
            r.SetFilled(False)
            board.Add(r)
            t = pcbnew.PCB_TEXT(board)
            t.SetText(p["ref"].upper())
            t.SetPosition(pcbnew.VECTOR2I(mm((x0+x1)/2), mm((y0+y1)/2)))
            t.SetLayer(layer)
            t.SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
            t.SetTextThickness(mm(0.1))
            board.Add(t)

# ── Save board ────────────────────────────────────────────────────────────────
print("Saving board...", flush=True)
board.BuildConnectivity()
pcbnew.SaveBoard(OUT, board)

# Print summary
print(f"Board written to {OUT}")
print(f"Outline: {W} x {H} mm = {W*H/100:.2f} cm2")
print(f"Footprints placed: {len(board.GetFootprints())}")
for fp in board.GetFootprints():
    pos = fp.GetPosition()
    print(f"  {fp.GetReference():8s} {fp.GetValue():25s} ({pcbnew.ToMM(pos.x):6.2f}, {pcbnew.ToMM(pos.y):6.2f}) rot={fp.GetOrientationDegrees():.0f} layer={board.GetLayerName(fp.GetLayer())}")

# SHA256
with open(OUT, "rb") as f:
    sha = hashlib.sha256(f.read()).hexdigest()
print(f"SHA256: {sha}")
