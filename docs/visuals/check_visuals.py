#!/usr/bin/env python3
"""Lightweight README/source/image checks; no RF or hardware operations."""
from pathlib import Path
import hashlib
import re
import runpy
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]


def anchors(text):
    return {re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-')
            for h in re.findall(r'^#{1,6} (.+)$', text, re.M)}


def check():
    readme = (ROOT / 'README.md').read_text()
    count = 0
    for dest in re.findall(r'\]\(([^ )]+)', readme):
        if '://' in dest:
            continue
        filename, _, anchor = dest.partition('#')
        target = ROOT / (filename or 'README.md')
        assert target.exists(), dest
        if anchor:
            assert anchor in anchors(target.read_text()), dest
        count += 1
    assert 'Router <====' not in readme
    assert 'Architecture chosen' in readme and 'ESP32-S3-WROOM-1U' in readme
    assert 'Historical C3 tracker concept' in readme
    for line in (ROOT / 'docs/visuals/SHA256SUMS').read_text().splitlines():
        expected, filename = line.split()
        assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected, filename
    topology = runpy.run_path(str(ROOT / 'docs/visuals/render_topology.py'))
    edges = topology['EDGES']
    assert sum(a == 'router' and b == 'host' for a, b, _ in edges) == 1
    assert ('host', 'tx', 'gated') in edges
    assert ('injector', 'sdr', 'DC-blocked IF') in edges
    assert ('lnb', 'injector', 'RF down; DC up same coax') in edges
    assert not any(a == 'router' and b == 'radio' for a, b, _ in edges)
    assert {b for a, b, _ in edges if a == 'host'} == {'radio', 'tracker', 'tx'}
    svg = ET.parse(ROOT / 'figures/receive-first-topology.svg')
    labels = ' '.join(svg.getroot().itertext())
    for phrase in ('ONE Ethernet', 'DC-blocked', 'Same LNB coax', 'NOT approved',
                   'not bench tested', 'Internet', 'not global'):
        assert phrase in labels, phrase
    print(f'PASS: {count} README local destinations/anchors; 3 hashes; topology invariants; SVG labels')


if __name__ == '__main__':
    check()
