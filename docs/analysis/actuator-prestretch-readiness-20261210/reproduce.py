#!/usr/bin/env python3
"""Read-only evidence reproduction. KiCad CLI, rsvg-convert and Pillow required."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
CORE = ROOT / 'tracker/hardware/pressure-controller-core'
results = []

def run(args):
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    results.append({'argv': args, 'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr})
    return p

sch = str(CORE / 'core.kicad_sch')
if run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(OUT / 'fresh-core.xml'), sch]).returncode:
    raise SystemExit('netlist export failed')
run([sys.executable, 'scripts/check_prestretch_actuator_presence.py', str(OUT / 'fresh-core.xml')])
for opt in ([], ['-O']):
    run([sys.executable] + opt + ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_prestretch_actuator_presence.py', '-v'])
run(['make', 'test-unit'])
run(['python3', 'scripts/param_ssot_check.py'])
if run(['kicad-cli', 'sch', 'export', 'svg', '-e', '-o', str(OUT), sch]).returncode:
    raise SystemExit('schematic render failed')
(OUT / 'test-results.json').write_text(json.dumps(results, indent=2) + '\n')
from PIL import Image, ImageDraw, ImageFont
subprocess.run(['rsvg-convert', '-w', '2400', '-b', 'white', '-o',
                str(OUT / 'core-native.png'), str(OUT / 'core.svg')], check=True)
im = Image.open(OUT / 'core-native.png').convert('RGB')
canvas = Image.new('RGB', (2400, im.height + 210), 'white')
canvas.paste(im, (0, 210))
d = ImageDraw.Draw(canvas)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 31)
sha = hashlib.sha256(Path(sch).read_bytes()).hexdigest()
for i, line in enumerate([
    'ACTUAL pressure-core schematic | CANDIDATE / NOT QUALIFIED',
    'No actuator branch: 0/7 required contract roles; pump remains disconnected.',
    'Unchanged circuit, newly measured presence gate. No routing or physical testing.',
    'Source schematic SHA256: ' + sha[:32],
]):
    d.text((40, 20 + i * 44), line, font=f, fill='#a02020' if i < 2 else '#202020')
canvas.save(OUT / 'actual-schematic-candidate.png')
(OUT / 'source-hashes.json').write_text(json.dumps({
    str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (CORE / 'generate.py', CORE / 'core.kicad_sch', CORE / 'core.xml', CORE / 'routing/batch6.kicad_pcb')
}, indent=2) + '\n')
expected = [0, 1, 0, 0, 0, 0, 0]
if [item['exit'] for item in results] != expected:
    raise SystemExit('Unexpected evidence exit status; inspect test-results.json')
print('Evidence verified: actual gate BLOCKED (1); tests/export PASS (0).')
