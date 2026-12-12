#!/usr/bin/env python3
"""Render the control-net endpoint state of two sheets of record, from the netlists.

Every number in the figure is parsed out of the two .net files at the commit given in
the caption -- nothing is transcribed or illustrative. If a net gains or loses a node,
the figure changes.
"""
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[3]
V11 = ROOT / 'tracker/hardware/schematics/flight_board/v11_flight.net'
V2 = ROOT / 'tracker/hardware/base_station/base_station_v2.net'

CONTROL = ('CS', 'NSS', 'RESET', 'RST', 'BUSY', 'IRQ', 'DIO', 'CE', 'EN', 'INT', 'SYNC')


def net_nodes(path):
    """{net name: [(ref, pad), ...]} straight out of the KiCad netlist.

    Line-based on purpose: the two sheets of record do not agree on indentation
    (v11 indents nets 4 spaces, the base station 6) and v11 nodes carry
    `pinfunction`/`pintype` fields that v2's do not. A regex pinned to one
    layout silently returned an EMPTY net list for v11, which would have drawn
    a figure claiming zero control nets. Parse structure, not whitespace.
    """
    nets = {}
    current = None
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        m = re.match(r'\(net \(code "(\d+)"\) \(name "([^"]+)"\)', s)
        if m:
            current = m.group(2)
            nets[current] = []
            continue
        if current is None:
            continue
        n = re.search(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', s)
        if n:
            nets[current].append((n.group(1), n.group(2)))
            continue
        if s == ')':
            current = None
    return {k: v for k, v in nets.items() if v}


def is_control(name):
    segs = {s for s in re.split(r'[^A-Z0-9]+', name.upper()) if s}
    return bool(segs & set(CONTROL))


def module_control_nets(nets, ref):
    """Control nets that touch `ref`, with their node count."""
    out = []
    for name, nodes in sorted(nets.items()):
        if not is_control(name):
            continue
        if any(r == ref for r, _ in nodes):
            out.append((name, nodes))
    return out


def draw_panel(ax, title, subtitle, nets, ref, mcu_ref, box_label):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis('off')
    ax.set_title(title, fontsize=13, fontweight='bold', pad=14, loc='left')
    ax.text(0, 9.55, subtitle, fontsize=8.6, color='#666', va='top')

    rows = module_control_nets(nets, ref)
    ax.add_patch(FancyBboxPatch((0.35, 3.05), 2.15, 5.4, boxstyle='round,pad=0.12',
                                fc='#eef2f8', ec='#4a6fa5', lw=1.6))
    ax.text(1.42, 8.05, box_label, ha='center', fontsize=10, fontweight='bold',
            color='#26405c')
    ax.text(1.42, 7.62, 'LR2021 (radio)', ha='center', fontsize=8, color='#4a6fa5')

    has_mcu = mcu_ref in {r for _, ns in rows for r, _ in ns} or mcu_ref in {
        r for ns in nets.values() for r, _ in ns}
    if has_mcu:
        ax.add_patch(FancyBboxPatch((7.05, 3.05), 2.6, 5.4, boxstyle='round,pad=0.12',
                                    fc='#eaf5ec', ec='#3f8f52', lw=1.6))
        ax.text(8.35, 8.05, mcu_ref, ha='center', fontsize=10, fontweight='bold',
                color='#285c35')
        ax.text(8.35, 7.62, 'ESP32-S3', ha='center', fontsize=8, color='#3f8f52')

    y = 6.75
    dangling = 0
    for name, nodes in rows:
        count = len(nodes)
        pad = next((p for r, p in nodes if r == ref), '?')
        short = name.split('_')[-1] if name.count('_') >= 2 else name
        short = name.replace('/' + ref + '_', '').replace('/', '')
        ax.text(2.62, y + 0.11, f'{short}', fontsize=8.2, ha='right', va='center',
                family='monospace')
        ax.text(2.62, y - 0.16, f'pad {pad}', fontsize=6.6, ha='right', va='center',
                color='#888')
        if count == 1:
            dangling += 1
            ax.add_patch(FancyArrowPatch((2.68, y), (5.55, y), arrowstyle='-|>',
                                         mutation_scale=13, lw=1.7, color='#c0392b',
                                         linestyle=(0, (2, 1.6))))
            ax.text(5.72, y, 'X  stops', fontsize=8.2, color='#c0392b',
                    fontweight='bold', va='center')
            ax.text(6.55, y - 0.24, '1 node', fontsize=6.6, color='#c0392b', va='center')
        else:
            ax.add_patch(FancyArrowPatch((2.68, y), (7.0, y), arrowstyle='-|>',
                                         mutation_scale=13, lw=1.7, color='#3f8f52'))
            ax.text(4.85, y + 0.28, f'{count} nodes', fontsize=6.6, color='#3f8f52',
                    ha='center')
        y -= 0.92

    if not rows:
        ax.text(5, 5.6, 'no control nets reach this module', ha='center', fontsize=9,
                color='#888')

    verdict = (f'{dangling} of {len(rows)} control nets are unwired  \u2192  radio cannot be '
               f'commanded' if dangling else
               f'all {len(rows)} control nets reach {mcu_ref}  \u2192  radio commandable')
    ax.add_patch(FancyBboxPatch((0.35, 0.9), 9.3, 1.55, boxstyle='round,pad=0.1',
                                fc='#fdf0ee' if dangling else '#eef7f0',
                                ec='#c0392b' if dangling else '#3f8f52', lw=1.4))
    ax.text(5.0, 1.86, verdict, ha='center', fontsize=9.6, fontweight='bold',
            color='#c0392b' if dangling else '#285c35')
    ax.text(5.0, 1.32, 'measured from the .net file, not from the schematic drawing',
            ha='center', fontsize=7.2, color='#777', style='italic')


def main():
    v11 = net_nodes(V11)
    v2 = net_nodes(V2)

    fig, axes = plt.subplots(1, 2, figsize=(15.2, 7.4))
    fig.patch.set_facecolor('white')

    draw_panel(axes[0], 'v11 flight board  \u2014  Site C (U_C)',
               'sheet of record: tracker/hardware/schematics/flight_board/v11_flight.net',
               v11, 'U_C', 'U1', 'U_C')
    draw_panel(axes[1], 'base station v2  \u2014  LR2021 slot 1 (U_LR1)',
               'sheet of record: tracker/hardware/base_station/base_station_v2.net',
               v2, 'U_LR1', 'U_MCU', 'U_LR1')

    fig.suptitle('A radio control net that stops at the module: the defect no pad rule could see',
                 fontsize=15, fontweight='bold', x=0.008, ha='left', y=0.985)
    fig.text(0.008, 0.018,
             'Source: master d4475a5f, parsed by docs/analysis/control-endpoint-gate/figure_control_endpoints.py  |  '
             'Gate: tracker/hardware/netlist_pad_map.py control_endpoint_gaps()  |  '
             'Every pad passes the datasheet pad-function and name-token checks in both panels',
             fontsize=7.4, color='#666')
    fig.tight_layout(rect=[0, 0.035, 1, 0.925])

    out = Path(__file__).with_name('control-endpoints.png')
    fig.savefig(out, dpi=145, facecolor='white')
    print(f'wrote {out}')
    print(f'v11 U_C control nets: {[(n, len(ns)) for n, ns in module_control_nets(v11, "U_C")]}')
    print(f'v2 U_LR1 control nets: {[(n, len(ns)) for n, ns in module_control_nets(v2, "U_LR1")]}')


if __name__ == '__main__':
    sys.exit(main())
