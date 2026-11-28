#!/usr/bin/env python3
"""assert_placement.py — placement assertions for hub_chip_level_42x38_placed.kicad_pcb.

Checks:
  1. 0 pad overlaps, 0 courtyard overlaps per side
  2. Nothing outside Edge.Cuts except SMA bodies (they straddle by design)
  3. No part under a through-hole pad land (AGENTS.md 1b)
  4. Total height per side <= 37.99 mm
"""
import json, os, re, math
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "hub_chip_level_42x38_placed.kicad_pcb")
STUDY = os.path.join(HERE, "..", "..", "..", "..", "docs", "analysis", "hub-chip-level-placements-fixed.json")
STUDY = os.path.normpath(STUDY)

with open(STUDY) as f:
    study = json.load(f)
W, H = study["W"], study["H"]

with open(BOARD) as f:
    content = f.read()

# ── Parse footprints ──────────────────────────────────────────────────────────
fps = []
current_fp = None
for line in content.split('\n'):
    if '(footprint ' in line and not line.strip().startswith(';;'):
        name = line.split('"')[1]
        current_fp = {'name': name, 'pads': [], 'at': None, 'layer': None, 'ref': None}
        fps.append(current_fp)
    elif current_fp and '(at ' in line and current_fp['at'] is None:
        m = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?:\s+([-\d.]+))?\)', line)
        if m:
            current_fp['at'] = (float(m.group(1)), float(m.group(2)))
            current_fp['rot'] = float(m.group(3)) if m.group(3) else 0.0
    elif current_fp and '(layer "' in line and current_fp['layer'] is None:
        m = re.search(r'\(layer "([^"]+)"\)', line)
        if m:
            current_fp['layer'] = m.group(1)
    elif current_fp and '(property "Reference" "' in line:
        m = re.search(r'"Reference" "([^"]+)"', line)
        if m:
            current_fp['ref'] = m.group(1)
    elif current_fp and '(pad ' in line:
        # Multi-line pad format:
        #   (pad "1" smd rect
        #       (at -4.55 -4.35)
        #       (size 0.65 1)
        #       (layers "F.Cu" "F.Paste" "F.Mask")
        #   )
        # We need to read ahead to get at/size/layers.
        m = re.search(r'\(pad "([^"]*)" (\w+) (\w+)', line)
        if m:
            pad = {
                'name': m.group(1), 'type': m.group(2), 'shape': m.group(3),
                'rel_x': 0.0, 'rel_y': 0.0, 'w': 0.0, 'h': 0.0,
                'thru': m.group(2) == 'thru_hole',
                'side': 'unknown'
            }
            current_fp['pads'].append(pad)
            current_fp['_in_pad'] = pad
    elif current_fp and current_fp.get('_in_pad') is not None:
        pad = current_fp['_in_pad']
        if '(at ' in line:
            m = re.search(r'\(at ([-\d.]+) ([-\d.]+)', line)
            if m:
                pad['rel_x'] = float(m.group(1))
                pad['rel_y'] = float(m.group(2))
        elif '(size ' in line:
            m = re.search(r'\(size ([-\d.]+) ([-\d.]+)', line)
            if m:
                pad['w'] = float(m.group(1))
                pad['h'] = float(m.group(2))
        elif '(layers ' in line:
            if '"F.Cu"' in line:
                pad['side'] = 'front'
            elif '"B.Cu"' in line:
                pad['side'] = 'back'
            elif '"*.Cu"' in line:
                pad['side'] = 'both'
        elif line.strip() == ')':
            current_fp['_in_pad'] = None

# Compute absolute positions (apply rotation)
import math
for fp in fps:
    if fp['at'] is None:
        continue
    fx, fy = fp['at']
    rot = fp.get('rot', 0.0)
    rad = math.radians(rot)
    cos_r, sin_r = math.cos(rad), math.sin(rad)
    for p in fp['pads']:
        rx, ry = p['rel_x'], p['rel_y']
        p['abs_x'] = fx + rx * cos_r - ry * sin_r
        p['abs_y'] = fy + rx * sin_r + ry * cos_r
        p['fp_ref'] = fp['ref']
        p['fp_layer'] = fp['layer']

# ── Assertion 1: Pad overlaps per side ────────────────────────────────────────
print("=== Assertion 1: Pad overlaps per side ===")
front_pads = [p for fp in fps for p in fp['pads'] if p.get('side') == 'front' and fp['at']]
back_pads = [p for fp in fps for p in fp['pads'] if p.get('side') == 'back' and fp['at']]

def check_overlaps(pads, side_name):
    overlaps = 0
    for i, p1 in enumerate(pads):
        for p2 in pads[i+1:]:
            dx = abs(p1['abs_x'] - p2['abs_x'])
            dy = abs(p1['abs_y'] - p2['abs_y'])
            if dx < (p1['w'] + p2['w'])/2 and dy < (p1['h'] + p2['h'])/2:
                print(f"  OVERLAP {side_name}: {p1['fp_ref']} pad {p1['name']} vs {p2['fp_ref']} pad {p2['name']}")
                overlaps += 1
    return overlaps

fo = check_overlaps(front_pads, "FRONT")
bo = check_overlaps(back_pads, "BACK")
print(f"  Front pad overlaps: {fo}")
print(f"  Back pad overlaps: {bo}")
print(f"  RESULT: {'PASS' if fo == 0 and bo == 0 else 'FAIL'}")

# ── Assertion 1b: Courtyard overlaps per side ─────────────────────────────────
print("\n=== Assertion 1b: Courtyard overlaps per side ===")
# We approximate courtyard as body + 0.25mm on each side.
# Body sizes from study
body_sizes = {}
for side in ("front", "back"):
    for p in study[side]:
        body_sizes[p["ref"]] = (p["w"], p["h"])

# Map ref_des to study ref
ref_to_study = {
    "U2": "LoRa2021F33-2G4",
    "U3": "MAX-M10S",
    "U4": "MS5611-01BA03",
    "J1": "SMA-433",
    "J2": "SMA-2G4",
    "U1": "RP2040-Zero",
    "U": "ESP32-C3-MINI-1",
    "C_CAP1": "C_CAP1 SCC3.3F radial",
    "C_CAP2": "C_CAP2 SCC3.3F radial",
}

crt_overlaps = 0
for side_name, side_layer in [("FRONT", "F.Cu"), ("BACK", "B.Cu")]:
    side_fps = [fp for fp in fps if fp['layer'] == side_layer and fp['at']]
    crt_rects = []
    for fp in side_fps:
        ref = fp['ref']
        study_ref = ref_to_study.get(ref)
        if study_ref not in body_sizes:
            continue
        w, h = body_sizes[study_ref]
        fx, fy = fp['at']
        crt_rects.append((ref, fx - w/2 - 0.25, fy - h/2 - 0.25, fx + w/2 + 0.25, fy + h/2 + 0.25))
    for i, (r1, x0a, y0a, x1a, y1a) in enumerate(crt_rects):
        for r2, x0b, y0b, x1b, y1b in crt_rects[i+1:]:
            if x0a < x1b and x0b < x1a and y0a < y1b and y0b < y1a:
                print(f"  COURTYARD OVERLAP {side_name}: {r1} vs {r2}")
                crt_overlaps += 1
print(f"  Courtyard overlaps: {crt_overlaps}")
print(f"  RESULT: {'PASS' if crt_overlaps == 0 else 'FAIL'}")

# ── Assertion 2: Nothing outside Edge.Cuts except SMA bodies ──────────────────
print("\n=== Assertion 2: Nothing outside Edge.Cuts except SMA bodies ===")
outside = []
for fp in fps:
    if fp['at'] is None:
        continue
    ref = fp['ref']
    study_ref = ref_to_study.get(ref)
    if study_ref not in body_sizes:
        continue
    w, h = body_sizes[study_ref]
    fx, fy = fp['at']
    x0, y0 = fx - w/2, fy - h/2
    x1, y1 = fx + w/2, fy + h/2

    if x0 < -0.05 or x1 > W + 0.05 or y0 < -0.05 or y1 > H + 0.05:
        if 'SMA' in fp['name']:
            print(f"  {ref}: body extends outside edge (by design for SMA)")
            print(f"    bounds: ({x0:.2f}, {y0:.2f}) to ({x1:.2f}, {y1:.2f})")
        else:
            print(f"  {ref}: OUTSIDE EDGE! bounds: ({x0:.2f}, {y0:.2f}) to ({x1:.2f}, {y1:.2f})")
            outside.append(ref)

print(f"  Parts outside edge (non-SMA): {len(outside)}")
print(f"  RESULT: {'PASS' if len(outside) == 0 else 'FAIL'}")

# ── Assertion 3: No part under a through-hole pad land ────────────────────────
print("\n=== Assertion 3: No part under a through-hole pad land (AGENTS.md 1b) ===")
thru_pads = [p for fp in fps for p in fp['pads'] if p.get('thru') and fp['at']]
print(f"  Through-hole pads: {len(thru_pads)}")

violations = 0
for tp in thru_pads:
    for fp in fps:
        if fp['at'] is None or fp['ref'] == tp['fp_ref']:
            continue
        # Check if this footprint is on the opposite side
        fp_side = 'front' if fp['layer'] == 'F.Cu' else 'back'
        tp_side = 'front' if tp['fp_layer'] == 'F.Cu' else 'back'
        if fp_side == tp_side:
            continue  # Same side is fine

        # Check if any pad of this fp is under the through-hole pad
        for p in fp['pads']:
            dx = abs(p['abs_x'] - tp['abs_x'])
            dy = abs(p['abs_y'] - tp['abs_y'])
            # Through-hole pad land size = pad size + 0.5mm annular ring margin
            if dx < (p['w'] + tp['w'])/2 + 0.5 and dy < (p['h'] + tp['h'])/2 + 0.5:
                print(f"  VIOLATION: {fp['ref']} pad {p['name']} under {tp['fp_ref']} thru-hole pad {tp['name']}")
                violations += 1

print(f"  Through-hole land violations: {violations}")
print(f"  RESULT: {'PASS' if violations == 0 else 'FAIL'}")

# ── Assertion 4: Total height per side <= H ───────────────────────────────────
print(f"\n=== Assertion 4: Total height per side <= {H} mm ===")
for side_name, side_layer in [("FRONT", "F.Cu"), ("BACK", "B.Cu")]:
    side_fps = [fp for fp in fps if fp['layer'] == side_layer and fp['at']]
    if not side_fps:
        print(f"  {side_name}: no parts")
        continue

    min_y = min(fp['at'][1] - body_sizes.get(ref_to_study.get(fp['ref'], ""), (0, 0))[1]/2
                for fp in side_fps)
    max_y = max(fp['at'][1] + body_sizes.get(ref_to_study.get(fp['ref'], ""), (0, 0))[1]/2
                for fp in side_fps)

    height = max_y - min_y
    print(f"  {side_name}: height = {height:.2f} mm (limit {H})")
    print(f"    y range: {min_y:.2f} to {max_y:.2f}")
    print(f"  RESULT: {'PASS' if height <= H + 0.01 else 'FAIL'}")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n=== SUMMARY ===")
print(f"Board: {W} x {H} mm = {W*H/100:.2f} cm2")
print(f"Footprints: {len(fps)}")
print(f"Front pads: {len(front_pads)}, Back pads: {len(back_pads)}")
print(f"Through-hole pads: {len(thru_pads)}")
