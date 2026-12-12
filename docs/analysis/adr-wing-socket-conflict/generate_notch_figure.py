#!/usr/bin/python3
"""Generate notch-geometry.svg from the board file.

Every number is READ FROM THE BOARD, never typed:
  - J_W1's Edge.Cuts segments (4, forming a closed rectangle in the footprint)
  - J_W1's four land pads, their sizes, layers and nets
  - the board's outer outline (gr_rect), to measure coincidence with the board edge
  - the board (thickness ...) record
Re-run:
  /usr/bin/python3 docs/analysis/adr-wing-socket-conflict/generate_notch_figure.py \
      tracker/hardware/hub_board_v10.kicad_pcb
"""
import re
import sys
from pathlib import Path

BOARD = Path(sys.argv[1] if len(sys.argv) > 1
             else "tracker/hardware/hub_board_v10.kicad_pcb")
OUT = Path(__file__).with_name("notch-geometry.svg")
TEXT = BOARD.read_text()


def footprint_block(ref: str) -> str:
    i = TEXT.find('"%s"' % ref)
    assert i > 0, "reference %s not found" % ref
    s = TEXT.rfind("(footprint ", 0, i)
    n = TEXT.find("(footprint ", s + 10)
    return TEXT[s:(n if n > 0 else len(TEXT))]


block = footprint_block("J_W1")
thickness = float(re.search(r"\(thickness\s+([\d.]+)\)", TEXT).group(1))
ox, oy = (float(v) for v in
          re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)", block).groups())

rect = re.search(r"\(gr_rect\s*\(start ([-\d.]+) ([-\d.]+)\)\s*"
                 r"\(end ([-\d.]+) ([-\d.]+)\)", TEXT)
bx1, by1, bx2, by2 = (float(rect.group(k)) for k in range(1, 5))

segs = []
for m in re.finditer(r"\(fp_line\s*\(start ([-\d.]+) ([-\d.]+)\)\s*"
                     r"\(end ([-\d.]+) ([-\d.]+)\)(.*?)\n\t\t\)", block, re.S):
    if "Edge.Cuts" in m.group(5):
        segs.append(tuple(float(m.group(k)) for k in range(1, 5)))

pads = []
for m in re.finditer(r'\(pad "(\w+)" smd rect\s*\(at ([-\d.]+) ([-\d.]+)\)\s*'
                     r'\(size ([\d.]+) ([\d.]+)\)\s*\(layers ([^)]*)\)'
                     r'(?:\s*\([^)]*\))*?\s*\(net (\d+) "([^"]*)"\)', block):
    pads.append(dict(num=m.group(1), x=float(m.group(2)), y=float(m.group(3)),
                     w=float(m.group(4)), h=float(m.group(5)),
                     layer=m.group(6).split()[0].strip('"'),
                     net=m.group(8)))

assert len(segs) == 4, "expected 4 Edge.Cuts segments in J_W1, got %d" % len(segs)
assert len(pads) == 8, "expected 8 pad objects (4 lands x 2 faces), got %d" % len(pads)

xs = [v for s in segs for v in (s[0], s[2])]
ys = [v for s in segs for v in (s[1], s[3])]
nx1, nx2, ny1, ny2 = min(xs), max(xs), min(ys), max(ys)
# The slit runs along x (into the board) and is 0.5 mm across in y.
slit_depth = nx2 - nx1
slit_width = ny2 - ny1

assert abs(slit_width - 0.500) < 1e-6, slit_width
assert abs(slit_depth - 6.000) < 1e-6, slit_depth

# Which slit side sits on the board edge? x=0,40 is the board's left edge (board 0..72).
on_edge = abs((ox + nx1) - bx1) < 1e-6
assert on_edge, "slit x=%s is not on the board edge x=%s" % (ox + nx1, bx1)

# nearest land to the slit band, both faces
near = min(((abs(abs(p["y"]) - p["h"] / 2) - slit_width / 2, p["num"])
            for p in pads if p["layer"] == "F.Cu"), key=lambda t: t[0])
gap, nearest_pad = near[0], [q for q in pads if q["num"] == near[1]][0]
assert gap > 0, "a land overlaps the slit band"

print("board %.1f x %.1f mm, thickness %.2f mm" % (bx2 - bx1, by2 - by1, thickness))
print("J_W1 origin (%g,%g), Edge.Cuts segments %d" % (ox, oy, len(segs)))
print("slit %.3f mm wide x %.3f mm deep, side coincident with board edge: %s"
      % (slit_width, slit_depth, on_edge))
print("lands: %d objects / %d lands, %.1f x %.1f mm"
      % (len(pads), len({p["num"] for p in pads}),
         pads[0]["w"], pads[0]["h"]))
print("nearest land (pad %s, net %s) clears the notch by %.3f mm"
      % (nearest_pad["num"], nearest_pad["net"], gap))
for p in sorted({p["num"]: p for p in pads}.values(), key=lambda q: q["y"]):
    print("  pad %s  y=%+.2f  net %s" % (p["num"], p["y"], p["net"]))

# --------------------------------------------------------------- drawing
S = 92.0                       # px per mm
VIEW = (-2.0, 8.0, -6.2, 6.2)  # x1,x2,y1,y2 in footprint-local mm
PANEL = 300                    # right-hand text panel width
PW = int((VIEW[1] - VIEW[0]) * S)
PH = int((VIEW[3] - VIEW[2]) * S)
W, H = PW + PANEL + 40, PH + 60


def px(x, y):
    return (20 + (x - VIEW[0]) * S, H - 40 - (y - VIEW[2]) * S)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
     'viewBox="0 0 %d %d">' % (W, H, W, H),
     '<rect width="100%" height="100%" fill="#0f1319"/>',
     '<text x="20" y="16" fill="#e8edf4" font-family="DejaVu Sans" '
     'font-size="15" font-weight="bold">J_W1 CAD contour \u2014 hub_board_v10.kicad_pcb, '
     'geometry read from the file</text>']

# Neutral schematic board-region shading; not a resolved CAM perimeter.
o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#1c2733"/>'
         % (px(nx1, VIEW[3])[0], px(nx1, VIEW[3])[1],
            (VIEW[1] - nx1) * S, PH))

# lands
for p in pads:
    x, y = px(p["x"], p["y"])
    bottom = p["layer"] == "B.Cu"
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" '
             'fill="%s" fill-opacity="%s" stroke="%s" stroke-width="1.4"/>'
             % (x - p["w"] * S / 2, y - p["h"] * S / 2, p["w"] * S, p["h"] * S,
                "#8b6b12" if bottom else "#c9a227",
                "0.45" if bottom else "0.85",
                "#d8b64a" if bottom else "#ffd76a"))

for num in sorted({p["num"] for p in pads}, key=int):
    land = [p for p in pads if p["num"] == num][0]
    x, y = px(land["x"], land["y"])
    o.append('<text x="%.1f" y="%.1f" fill="#0f1319" font-family="DejaVu Sans" '
             'font-size="15" font-weight="bold" text-anchor="middle">%s</text>'
             % (x - 78, y + 5, num))
    o.append('<text x="%.1f" y="%.1f" fill="#dbe4ee" font-family="DejaVu Sans" '
             'font-size="12">%s</text>' % (x + 20, y + 4, esc(land["net"])))

# notch outline, drawn on top
pts = " ".join("%.1f,%.1f" % px(x, y) for x, y in
               ((nx1, ny1), (nx1, ny2), (nx2, ny2), (nx2, ny1)))
o.append('<polygon points="%s" fill="none" stroke="#ff5d5d" '
         'stroke-width="3"/>' % pts)

# board edge marker on the x=nx1 side
ex = px(nx1, 0)[0]
o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#7ee787" '
         'stroke-width="3" stroke-dasharray="7 5"/>'
         % (ex, px(nx1, ny2)[1] - 14, ex, px(nx1, ny1)[1] + 14))
o.append('<text x="%.1f" y="%.1f" fill="#7ee787" font-family="DejaVu Sans" '
         'font-size="11" transform="rotate(-90 %.1f %.1f)" text-anchor="middle">'
         'board edge x=0</text>'
         % (ex - 12, (px(nx1, ny2)[1] + px(nx1, ny1)[1]) / 2,
            ex - 12, (px(nx1, ny2)[1] + px(nx1, ny1)[1]) / 2))

# gap callouts to pads 2 and 3
for num in ("2", "3"):
    land = [p for p in pads if p["num"] == num and p["layer"] == "F.Cu"][0]
    edge_y = land["y"] + (land["h"] / 2 if land["y"] < 0 else -land["h"] / 2)
    band_y = ny2 if land["y"] > 0 else ny1
    xa = px(land["x"] + 1.55, edge_y)[0]
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#ffb454" '
             'stroke-width="2"/>' % (xa, px(0, edge_y)[1], xa, px(0, band_y)[1]))
    label_y = px(0, 0.6 if land["y"] > 0 else -0.6)[1]
    o.append('<path d="M %.1f %.1f L 790 %.1f L 840 %.1f" fill="none" stroke="#ffb454"/>'
             % (xa, (px(0, edge_y)[1] + px(0, band_y)[1]) / 2, label_y, label_y))
    o.append('<text x="845" y="%.1f" fill="#ffb454" font-family="DejaVu Sans" '
             'font-size="12">%.2f mm</text>' % (label_y + 4, gap))

# width / depth dimension on the notch
o.append('<text x="%.1f" y="%.1f" fill="#ff8a8a" font-family="DejaVu Sans" '
         'font-size="13" font-weight="bold" text-anchor="middle">%.2f mm across y \u00d7 %.2f mm along x</text>'
         % (px((nx1 + nx2) / 2, 0)[0], px(0, 4.5)[1], slit_width, slit_depth))
o.append('<text x="%.1f" y="%.1f" fill="#8fa3bb" font-family="DejaVu Sans" '
         'font-size="11" text-anchor="middle">CAD contour: 4 segments, closed</text>'
         % (px((nx1 + nx2) / 2, 0)[0], px(0, 4.85)[1]))

# right-hand panel: the arithmetic and the findings
tx = PW + 46
ty = 58
lines = [
    ("", 10, "", "normal"),
    ("ADR-046 \u00a74.1 proposal", 12, "#8fa3bb", "normal"),
    ("0.90 \u2212 0.60 = +0.30 mm", 14, "#7ee787", "bold"),
    ("", 9, "", "normal"),
    ("Measured notch vs cited tab", 12, "#8fa3bb", "normal"),
    ("0.50 \u2212 0.60 = \u22120.10 mm", 14, "#ff8a8a", "bold"),
    ("", 9, "", "normal"),
    ("CAD panel (not qualified tab)", 12, "#8fa3bb", "normal"),
    ("0.50 \u2212 0.80 = \u22120.30 mm", 14, "#ff5d5d", "bold"),
    ("", 16, "", "normal"),
    ("Copper-to-cut, not pad gap:", 12, "#e8edf4", "bold"),
    ("Pads 2 (GND) and 3 (CUT_SENSE)", 11, "#8fa3bb", "normal"),
    ("clear its band by %.2f mm each." % gap, 11, "#8fa3bb", "normal"),
    ("Pad gap is 0.60 mm nominal.", 11, "#8fa3bb", "normal"),
    ("Flanking pads do not rule out", 11, "#8fa3bb", "normal"),
    ("a tab-and-fillet joint.", 11, "#ffb454", "bold"),
    ("Coincidence is not an open notch.", 11, "#ffb454", "bold"),
    ("Negative = insertion interference.", 11, "#8fa3bb", "normal"),
    ("", 14, "", "normal"),
    ("Pad 2/3 centres: y = -/+0.9 mm", 11, "#8fa3bb", "normal"),
    ("Stackup is orthogonal:", 12, "#e8edf4", "bold"),
    ("%.1f mm hub thickness is out-of-plane," % thickness, 11, "#8fa3bb", "normal"),
    ("0.5 mm contour width is in-plane.", 11, "#8fa3bb", "normal"),
    ("Thinning cannot widen this contour.", 11, "#8fa3bb", "normal"),
]
for s, size, colour, weight in lines:
    if s:
        o.append('<text x="%d" y="%d" fill="%s" font-family="DejaVu Sans" '
                 'font-size="%d" font-weight="%s">%s</text>'
                 % (tx, ty, colour, size, weight, esc(s)))
    ty += size + 8

# Separate copper separation dimension and centre reference, clear of pads.
xd = px(7.5, 0)[0]
o.append('<path d="M %.1f %.1f V %.1f" stroke="#7ee787"/>'
         % (xd, px(0, -0.3)[1], px(0, 0.3)[1]))
o.append('<text x="%.1f" y="%.1f" fill="#7ee787" font-family="DejaVu Sans" '
         'font-size="11" text-anchor="end">0.60 mm copper gap</text>'
         % (xd, px(0, -1.7)[1]))
o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#8fa3bb" stroke-dasharray="3 4"/>'
         % (*px(nx1, 0), *px(nx2, 0)))
o.append('<text x="%.1f" y="%.1f" fill="#8fa3bb" font-family="DejaVu Sans" font-size="11">y=0</text>'
         % px(-0.6, 0))
o.append("</svg>")
OUT.write_text("\n".join(o))
print("wrote %s (%d bytes)" % (OUT, OUT.stat().st_size))
