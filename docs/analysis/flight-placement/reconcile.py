#!/usr/bin/python3
"""Read-only, pinned PCB/source inventory. No board generation or footprint substitution."""
import collections
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import pcbnew
from measure import polygon_set

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
SOURCE = '8db04cace66df61421e4cc2ebe178e45dd67ff34'
NET = 'tracker/hardware/schematics/flight_board/minimum-relay/v11_minimum_relay.net'
BOARD = 'tracker/hardware/hub_board_v10.kicad_pcb'
MECHANICAL = {f'{p}{i}' for p in ('H', 'HW') for i in range(1, 5)}
RETIRED = {'U_C', 'U_E28'}


def git_bytes(path):
    return subprocess.check_output(['git', 'show', f'{SOURCE}:{path}'], cwd=ROOT)


def parse(text):
    """Small strict S-expression reader: quoted strings use JSON escapes."""
    stack, roots = [], []
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text):
        if t == '(':
            node = []
            (stack[-1] if stack else roots).append(node)
            stack.append(node)
        elif t == ')':
            if not stack:
                raise ValueError('unbalanced closing parenthesis')
            stack.pop()
        else:
            if not stack:
                raise ValueError('atom outside expression')
            stack[-1].append(json.loads(t) if t.startswith('"') else t)
    if stack or len(roots) != 1:
        raise ValueError('unbalanced or multiple expressions')
    return roots[0]


def children(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def field(node, key, default=''):
    found = children(node, key)
    return found[0][1] if found else default


def source_rows(text):
    tree = parse(text)
    rows = {}
    for c in children(tree, 'components')[0][1:]:
        ref = field(c, 'ref')
        if ref in rows:
            raise ValueError('duplicate ref ' + ref)
        rows[ref] = dict(value=field(c, 'value'), footprint=field(c, 'footprint'), endpoints={})
    for net in children(tree, 'nets')[0][1:]:
        for n in children(net, 'node'):
            ref, pin = field(n, 'ref'), field(n, 'pin')
            if pin in rows[ref]['endpoints']:
                raise ValueError('duplicate endpoint')
            rows[ref]['endpoints'][pin] = dict(net=field(net, 'name'), function=field(n, 'pinfunction'))
    return rows


def fp_info(fp):
    copper = [p for p in fp.Pads() if p.GetNumber() and p.GetLayerSet().CuStack()]
    nets = {}
    for p in copper:
        nets.setdefault(p.GetNumber(), set()).add(p.GetNetname())
    if any(len(v) != 1 for v in nets.values()):
        raise ValueError('same numbered pad carries different nets')
    side = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    shape = polygon_set(fp.GetCourtyard(side))
    return dict(value=fp.GetValue(), footprint=fp.GetFPID().GetUniStringLibId(),
                pad_numbers=sorted(nets), numbered_copper_pads=len(copper),
                endpoints={k: next(iter(v)) for k, v in nets.items() if next(iter(v))},
                courtyard_mm2=round(shape.area, 6) if not shape.is_empty else None,
                courtyard_bounds_mm=list(shape.bounds) if not shape.is_empty else None)


def action(ref, current, target):
    if target is None:
        if ref in MECHANICAL:
            return 'keep', ['mechanical-only; retain both-face load-path reservation']
        if ref in RETIRED:
            return 'remove', ['legacy extra radio; absent from minimum-relay source; not an alias']
        return 'unmatched', ['PCB-only identity requires adjudication; do not delete']
    if current is None:
        return 'add', ['source-only component; no current footprint mapping']
    reasons = []
    for key in ('value', 'footprint'):
        if current[key] != target[key]:
            reasons.append(key + ' differs (see both records)')
    if current['endpoints'] != {p: v['net'] for p, v in target['endpoints'].items()}:
        reasons.append('numbered-pad net assignment differs; same ref is not electrical equivalence')
    return ('change' if reasons else 'keep'), reasons or ['value, footprint ID and connected pad/net signature agree']


def library_path(fid):
    lib, name = fid.split(':', 1)
    if lib in ('balloon_flight_v9', 'balloon_flight_v11'):
        v = lib.rsplit('_', 1)[1]
        return f'tracker/hardware/schematics/flight_board/{v}_lib/{lib}.pretty/{name}.kicad_mod', True
    if lib == 'Tracker_Mechanical':
        return f'tracker/hardware/footprints/tracker_mechanical.pretty/{name}.kicad_mod', True
    return f'/usr/share/kicad/footprints/{lib}.pretty/{name}.kicad_mod', False


def main():
    raw = git_bytes(NET)
    source = source_rows(raw.decode())
    board = pcbnew.LoadBoard(str(ROOT / BOARD))
    current = {f.GetReference(): fp_info(f) for f in board.GetFootprints()}
    if len(current) != len(list(board.GetFootprints())):
        raise ValueError('duplicate PCB reference')
    rows = []
    with tempfile.TemporaryDirectory(prefix='flight-reconcile-') as tmp:
        for ref in sorted(current.keys() | source.keys()):
            c, s = current.get(ref), source.get(ref)
            a, reasons = action(ref, c, s)
            row = dict(ref=ref, action=a, reasons=reasons, current=c, source=s,
                       mapping='same-reference candidate' if c and s else 'no source mapping' if c else 'no PCB mapping')
            if s:
                path, repo = library_path(s['footprint'])
                try:
                    data = git_bytes(path) if repo else Path(path).read_bytes()
                    local = Path(tmp) / 'part.kicad_mod'
                    local.write_bytes(data)
                    fp = pcbnew.FootprintLoad(tmp, 'part')
                    if not fp:
                        raise ValueError('KiCad rejected footprint')
                    geom = fp_info(fp)
                    missing = sorted(set(s['endpoints']) - set(geom['pad_numbers']))
                    row['source_geometry'] = dict(path=path, origin='pinned git' if repo else 'installed KiCad library',
                        sha256=hashlib.sha256(data).hexdigest(), **geom, missing_connected_pads=missing)
                except (OSError, ValueError, subprocess.CalledProcessError) as e:
                    row['source_geometry'] = dict(error=str(e), courtyard_mm2=None)
                issues = []
                g = row['source_geometry']
                if 'error' in g: issues.append('source footprint unresolved')
                if g.get('missing_connected_pads'): issues.append('source connected pins absent from footprint: ' + ','.join(g['missing_connected_pads']))
                if g['courtyard_mm2'] is None: issues.append('no usable source courtyard')
                if ref == 'U_HUB_CVT': issues.append('part TODO(unverified); placeholder package is not qualified')
                if ref in ('U2', 'U3'): issues.append('radio land-pattern/vendor RF and antenna reservations require qualification')
                if ref.startswith('J_W'): issues.append('retain existing wing mating/load-path geometry; source library is not permission to shrink')
                row['reservation_unknowns'] = issues
            rows.append(row)
    summary = dict(current_footprints=len(current), source_components=len(source),
                   proposed_inventory_count=len(source) + len(MECHANICAL),
                   qualified_total_reservation_mm2=None,
                   mechanical_reservations_without_courtyard=sorted(MECHANICAL),
                   connected_source_pins_missing_from_lands=sum(len(r.get('source_geometry', {}).get('missing_connected_pads', [])) for r in rows),
                   actions=dict(collections.Counter(r['action'] for r in rows)),
                   same_reference_candidates=len(current.keys() & source.keys()),
                   pcb_only=sorted(current.keys() - source.keys()), source_only=sorted(source.keys() - current.keys()),
                   unknown_reservation_refs=[r['ref'] for r in rows if r.get('reservation_unknowns')],
                   missing_source_courtyard_refs=[r['ref'] for r in rows if r.get('source_geometry', {}).get('courtyard_mm2', 0) is None],
                   source_library_courtyard_sum_mm2=round(sum(r.get('source_geometry', {}).get('courtyard_mm2') or 0 for r in rows),6),
                   added_library_courtyard_sum_mm2=round(sum(r.get('source_geometry', {}).get('courtyard_mm2') or 0 for r in rows if r['action']=='add'),6))
    report = dict(source_commit=SOURCE, source_netlist=NET, source_sha256=hashlib.sha256(raw).hexdigest(),
                  board=BOARD, board_sha256=hashlib.sha256((ROOT/BOARD).read_bytes()).hexdigest(),
                  kicad_version=pcbnew.Version(), summary=summary, rows=rows)
    (OUT/'population-reconciliation.json').write_text(json.dumps(report,indent=2)+'\n')
    lines = ['# Per-reference population reconciliation', '',
             'Generated by `reconcile.py`; proposed ECO only, no PCB changes. `keep` means inventory retention, NOT electrical/layout qualification.', '',
             '| Ref | Action | Current value / footprint | Source value / footprint | Source courtyard mm² | Reason / unresolved reservation |',
             '|---|---|---|---|---:|---|']
    for r in rows:
        def desc(x): return (x['value']+' / '+x['footprint']).replace('|','/') if x else '—'
        lines.append('| '+' | '.join([r['ref'],r['action'],desc(r['current']),desc(r['source']),str(r.get('source_geometry',{}).get('courtyard_mm2','—')), '; '.join(r['reasons']+r.get('reservation_unknowns',[]))])+' |')
    (OUT/'population-inventory.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
