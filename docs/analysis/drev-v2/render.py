"""Render source connectivity, not a PCB or a native KiCad schematic.
Run: python3 docs/analysis/drev-v2/render.py (Pillow required).
"""
from pathlib import Path
import hashlib
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE = "c02eab395294e53e7fbbc7eb68ed51f32f67fbbf"
NET = "tracker/hardware/base_station/base_station_v2.net"
before = subprocess.check_output(["git", "show", f"{BASELINE}:{NET}"], cwd=ROOT, text=True)
after = (ROOT / NET).read_text()
image = Image.new("RGB", (1400, 850), "#0f172a")
d = ImageDraw.Draw(image)
font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def text(x, y, s, size=24, color="#e2e8f0"):
    d.text((x, y), s, font=ImageFont.truetype(font_path, size), fill=color)
def pinmap(content):
    pins = {}
    for name, body in re.findall(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\n    \)', content, re.S):
        for p in re.findall(r'\(node \(ref "D_REV"\) \(pin "([^"]+)"\)\)', body):
            pins[p] = name
    return pins
text(40, 25, "Base-station v2 | D_REV SS34 polarity repair", 36)
text(40, 80, "SOURCE CONNECTIVITY DIAGRAM — not PCB routing / not a board render", 26, "#fbbf24")
for i, (name, content, col) in enumerate([("BEFORE", before, "#fb7185"), ("AFTER", after, "#34d399")]):
    y = 160 + i * 240
    p = pinmap(content)
    raw = next(k for k, v in p.items() if v == "VIN_RAW")
    prot = next(k for k, v in p.items() if v == "VIN_PROT")
    text(40, y, name, 30, col)
    text(260, y, "J_PWR.1 / VIN_RAW", 24)
    text(900, y, "VIN_PROT / downstream", 24)
    cy = y + 100
    d.line([(290, cy), (1080, cy)], fill=col, width=5)
    # Diode bar always K/pad1; triangle points A -> K.
    kx, ax = (660, 740) if raw == "1" else (740, 660)
    d.polygon([(ax, cy-28), (ax, cy+28), (kx, cy)], fill="#0f172a", outline=col, width=4)
    d.line([(kx, cy-32), (kx, cy+32)], fill=col, width=5)
    text(490, y+45, f"pad {raw} / {'K' if raw == '1' else 'A'}", 23, col)
    text(780, y+45, f"pad {prot} / {'K' if prot == '1' else 'A'}", 23, col)
    text(260, y+145, "Reversed for RAW → PROT delivery" if raw == "1" else "Corrected A → K direction for RAW → PROT delivery", 24, col)
text(40, 650, "Authority: KiCad SS34 → SB120: 1=K, 2=A; D_SMA cathode bar on pad-1 side.", 23)
text(40, 690, "U_REG untouched (PR801). 9–18 V input vs 17 V regulator limit still BLOCKED.", 23, "#fbbf24")
text(40, 730, "No power qualification, continuity, assembly, or damage claim. Other branches omitted.", 22)
text(40, 780, f"Before {BASELINE[:12]} | after net SHA256 {hashlib.sha256(after.encode()).hexdigest()[:20]}", 21)
image.save(HERE / "before-after.png")
