#!/usr/bin/env python3
"""Deterministic receive-first topology; run from any directory."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'svg.fonttype': 'none',
                     'svg.hashsalt': 'receive-first-v1', 'font.size': 15})
EDGES = [('lnb', 'injector', 'RF down; DC up same coax'),
         ('supply', 'injector', 'DC'), ('injector', 'sdr', 'DC-blocked IF'),
         ('sdr', 'host', 'USB'), ('router', 'host', 'ONE Ethernet'),
         ('web', 'router', 'Internet'), ('host', 'radio', 'pending'),
         ('host', 'tracker', 'pending'), ('host', 'tx', 'gated')]


def render():
    fig, ax = plt.subplots(figsize=(9, 14), dpi=160)
    fig.patch.set_facecolor('#f5f8fc')
    ax.set(xlim=(0, 9), ylim=(0, 14)); ax.axis('off')
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    texts = []
    def text(x, y, s, size=15, color='#17334c', **kw):
        t = ax.text(x, y, s, ha='center', va='center', fontsize=size, color=color, **kw)
        texts.append(t)
    def box(x, y, w, h, s, color='#e1ecf5'):
        ax.add_patch(FancyBboxPatch((x-w/2, y-h/2), w, h,
                     boxstyle='round,pad=0.02,rounding_size=0.12',
                     facecolor=color, edgecolor='#46718d', linewidth=1.5))
        text(x, y, s)
    def arrow(a, b, dashed=False, both=False, color='#147d91'):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<->' if both else '-|>',
                     mutation_scale=17, linewidth=2, color=color,
                     linestyle='--' if dashed else '-'))
    text(4.5, 13.55, 'Receive first · independent paths', 23, weight='bold')
    text(4.5, 13.05, 'Accepted direction / proposed wiring / not bench tested', 14)
    box(4.5, 12.25, 7.8, .7, 'QO-100 → fixed dish + compatible PLL LNB')
    arrow((4.1, 11.88), (4.1, 10.65)); arrow((4.85, 10.65), (4.85, 11.88), color='#b55a13')
    text(2.4, 11.3, 'RF down', 15); text(6.7, 11.3, 'DC up', 15, '#a24909')
    text(6.7, 10.83, 'Same LNB coax', 12)
    box(4.5, 10.22, 3.2, .75, 'Protected injector')
    box(1.3, 10.22, 2.2, .75, 'Protected\nLNB supply')
    arrow((2.42, 10.22), (2.88, 10.22), color='#b55a13')
    arrow((4.5, 9.83), (4.5, 8.92))
    text(6.8, 9.4, 'DC-blocked\nSDR port / IF', 14)
    box(4.5, 8.52, 3.2, .75, 'IF-capable USB SDR')
    arrow((4.5, 8.12), (4.5, 7.25)); text(5.2, 7.7, 'USB', 14)
    box(4.5, 6.8, 3.2, .85, 'HOST\nBanana Pi / computer', '#c4e7e5')
    box(1.3, 6.8, 2.2, .85, 'Router')
    arrow((2.42, 6.8), (2.88, 6.8), both=True)
    text(1.65, 6.05, 'ONE Ethernet', 13)
    box(1.3, 8.52, 2.2, .75, 'BATC WebSDR\nremote RX', '#eae6f5')
    arrow((1.3, 8.12), (1.3, 7.25)); text(2.4, 7.7, 'Internet', 13)
    arrow((3.5, 6.35), (2.3, 4.85), dashed=True, both=True)
    arrow((5.5, 6.35), (6.7, 4.85), dashed=True, both=True)
    text(4.5, 5.35, 'Separate host interfaces\nselection / validation pending', 13)
    box(2.3, 4.35, 3.8, .95, 'Balloon controller / radio\nESP32-S3 + LR2021')
    box(6.7, 4.35, 3.8, .95, 'Moving Yagi tracker\nindependent of fixed dish')
    text(4.5, 3.52, 'Balloon system: developmental, not a ready service', 14)
    arrow((6.13, 6.8), (8.75, 6.8), dashed=True, color='#995786')
    arrow((8.75, 6.8), (8.75, 2.55), dashed=True, color='#995786')
    arrow((8.75, 2.55), (8.3, 2.55), dashed=True, color='#995786')
    box(4.5, 2.55, 7.5, 1.0, 'FUTURE TX · host → separate TX chain → uplink\nHardware / waveform / licence / operator gates\nNOT approved or implemented', '#f0e2ed')
    text(4.5, 1.6, 'Solid = proposed RX / data     Amber = LNB DC only', 13)
    text(4.5, 1.2, 'Dashed = pending interface or gated future path', 13)
    text(4.5, .65, 'QO-100 footprint is not global; no availability guarantee.\nConcept topology, not a wiring approval or part selection.', 13)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bounds = [t.get_window_extent(renderer).expanded(1.01, 1.04) for t in texts]
    for i, b in enumerate(bounds):
        assert fig.bbox.contains(b.x0, b.y0) and fig.bbox.contains(b.x1, b.y1), texts[i].get_text()
        for j in range(i):
            assert not b.overlaps(bounds[j]), (texts[i].get_text(), texts[j].get_text())
    out = ROOT / 'figures'; out.mkdir(exist_ok=True)
    for ext in ('svg', 'png'):
        p = out / f'receive-first-topology.{ext}'
        fig.savefig(p, metadata={'Date': None} if ext == 'svg' else {'Software': 'receive-first-v1'})
        assert p.stat().st_size > 1000
    print(f'PASS: {len(texts)} label bounds; no text collisions; SVG + PNG written')
    plt.close(fig)


if __name__ == '__main__':
    render()
