#!/usr/bin/env python3
"""Fail-closed netlist -> footprint resolution and named-pad existence gate.

Recovery/attribution: cron_d8efdb0f2869_20261211_130430's unlanded
balloon-run-20261211b/tracker/hardware/netlist_pad_map.py supplied the resolution
approach and defect controls. Reworked to reuse the existing S-expression reader,
not its whitespace-sensitive regex parser or net-name function heuristics.

WHAT THIS DOES NOT PROVE: datasheet functions, electrical correctness, ERC, DRC,
or fabrication readiness. In particular swapping MISO/MOSI still passes this gate.
Exit 0 = measured pass, 1 = measured defect, 2 = cannot measure (REFUSED).
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys

from base_station.gen_base_station_schematic import parse_sexpr, kids

# The stock KiCad root is used only for lib_ids NOT declared in the project's own
# fp-lib-table. It is overridable (--footprint-root) so a caller can supply a hermetic
# root, but the default is the real install and a missing root still REFUSES (exit 2):
# "I could not measure" is never a pass. CI's KiCad-free job sets it explicitly rather
# than the gate silently guessing a root that does not exist there.
STOCK = Path('/usr/share/kicad/footprints')


def tree(path, kind):
    # The shared reader returns only the first expression. Wrap the input so
    # trailing/truncated content cannot be silently ignored by this gate.
    text = '\n'.join(line for line in path.read_text().splitlines()
                     if not line.lstrip().startswith('#'))
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[^\s()]+|[()]', text)
    depth = 0
    for token in tokens:
        depth += (token == '(') - (token == ')')
        if depth < 0:
            raise ValueError(f'{path}: unmatched closing parenthesis')
    if depth:
        raise ValueError(f'{path}: unclosed expression')
    roots = parse_sexpr('(' + text + ')')
    if len(roots) != 1 or not isinstance(roots[0], list) or not roots[0] or roots[0][0] != kind:
        raise ValueError(f'{path}: expected one {kind} expression')
    return roots[0]


def value(node, key):
    matches = kids(node, key)
    if len(matches) != 1 or len(matches[0]) != 2:
        raise ValueError(f'expected one {key} value')
    raw = matches[0][1]
    return json.loads(raw) if raw.startswith('"') else raw


def audit(netlist, stock, required):
    doc = tree(netlist, 'export')
    sections = kids(doc, 'components')
    nets = kids(doc, 'nets')
    if len(sections) != 1 or len(nets) != 1:
        raise ValueError('expected components and nets sections')
    comps = {}
    for comp in kids(sections[0], 'comp'):
        ref = value(comp, 'ref')
        if ref in comps:
            raise ValueError(f'duplicate reference {ref}')
        comps[ref] = value(comp, 'footprint')
    if not comps:
        raise ValueError('no components')
    pins = {}
    for net in kids(nets[0], 'net'):
        name = value(net, 'name')
        for node in kids(net, 'node'):
            pair = value(node, 'ref'), value(node, 'pin')
            if pair[0] not in comps or pair in pins:
                raise ValueError(f'unknown or duplicate net node {pair}')
            pins[pair] = name
    if not pins:
        raise ValueError('no connected nodes to measure')
    libraries = {}
    table = netlist.parent / 'fp-lib-table'
    if table.exists():
        for lib in kids(tree(table, 'fp_lib_table'), 'lib'):
            nick = value(lib, 'name')
            if nick in libraries or value(lib, 'type') != 'KiCad':
                raise ValueError(f'duplicate/unsupported library {nick}')
            uri = value(lib, 'uri').replace('${KIPRJMOD}', str(netlist.parent))
            if '${' in uri:
                raise ValueError(f'unresolved library variable: {uri}')
            path = Path(uri)
            libraries[nick] = path if path.is_absolute() else netlist.parent / path
    problems = [f'{ref}: REQUIRED reference absent' for ref in required if ref not in comps]
    for ref, lib_id in comps.items():
        if ':' not in lib_id:
            problems.append(f'{ref}: invalid lib_id {lib_id!r}')
            continue
        nick, item = lib_id.split(':', 1)
        if not nick or not item or any(c in nick + item for c in '/\\'):
            raise ValueError(f'invalid library path: {lib_id!r}')
        if nick in libraries:
            library = libraries[nick]
        else:
            if not stock.is_dir():
                raise ValueError(f'KiCad footprint root missing: {stock}')
            library = stock / (nick + '.pretty')
        path = library / (item + '.kicad_mod')
        if not path.is_file():
            problems.append(f'{ref}: {lib_id} DOES NOT RESOLVE: {path}')
            continue
        fp = tree(path, 'footprint')
        available = set()
        for pad in kids(fp, 'pad'):
            if len(pad) < 2:
                raise ValueError(f'malformed pad in {path}')
            raw = pad[1]
            number = json.loads(raw) if raw.startswith('"') else raw
            if number:
                available.add(number)
        if not available:
            raise ValueError(f'no numbered pads in {path}')
        for (r, pin), name in pins.items():
            if r == ref and pin not in available:
                problems.append(f'{ref}: net {name!r} names pad {pin!r}, which DOES NOT EXIST in {path}')
    return len(comps), len(pins), problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--netlist', required=True, type=Path)
    ap.add_argument('--footprint-root', type=Path,
                    default=Path(os.environ.get('NETLIST_PAD_FOOTPRINT_ROOT', STOCK)))
    ap.add_argument('--require-refs', default='')
    args = ap.parse_args(argv)
    try:
        count, pins, problems = audit(args.netlist.resolve(), args.footprint_root,
                                     filter(None, args.require_refs.split(',')))
    except (OSError, ValueError, TypeError, IndexError, StopIteration, RecursionError) as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        return 2
    for problem in problems:
        print('FAIL: ' + problem)
    print(f'netlist-pad-map: {"FAIL" if problems else "PASS"}: '
          f'{count} components, {pins} connected nodes, {len(problems)} defects; '
          'resolution/existence only, NOT electrical function/ERC/DRC')
    return int(bool(problems))


if __name__ == '__main__':
    sys.exit(main())
