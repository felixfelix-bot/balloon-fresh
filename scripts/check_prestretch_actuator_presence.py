#!/usr/bin/env python3
"""Necessary actuator-presence contract only; NEVER a safe-to-arm verdict.

Canonical role refs/nets are a checker interface, not selected parts. A future
circuit must explicitly reconcile this contract, rather than rename arbitrary
parts to pass. Accepts KiCad XML; export the current schematic before invoking.
Exit 0: structural presence only, 1: measured missing/wrong structure, 2: refused.
No ratings, independent-cutoff behavior, PCB copper or physical relief proved.
"""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

# libsource.part and pins for abstract contract fixtures, NOT a production BOM.
ROLES = {
    'F_PUMP': ('Fuse', {'1': 'LOAD_IN', '2': 'PUMP_FUSED'}),
    'K_CUTOFF': ('Relay_SPST', {'1': 'SAFETY_ENABLE', '2': 'GND',
                              '3': 'PUMP_FUSED', '4': 'PUMP_SAFE'}),
    'J_PUMP': ('Conn_01x02', {'1': 'PUMP_SAFE', '2': 'PUMP_LOW'}),
    'Q_PUMP': ('Q_NMOS_GSD', {'1': 'PUMP_GATE', '2': 'GND', '3': 'PUMP_LOW'}),
    'R_PD': ('R', {'1': 'PUMP_GATE', '2': 'GND'}),
    'R_GATE': ('R', {'1': 'PUMP_CMD', '2': 'PUMP_GATE'}),
    'D_PUMP': ('D', {'1': 'PUMP_SAFE', '2': 'PUMP_LOW'}),
}


def inspect(path):
    root = ET.parse(path).getroot()
    if root.tag != 'export' or root.find('components') is None or root.find('nets') is None:
        raise ValueError('not a KiCad XML netlist with components and nets')
    comps = {}
    for comp in root.findall('./components/comp'):
        ref = comp.get('ref')
        if not ref or ref in comps:
            raise ValueError('missing/duplicate component reference')
        comps[ref] = comp
    if not comps:
        raise ValueError('empty component inventory')
    pins = {}
    net_names = set()
    for net in root.findall('./nets/net'):
        name = net.get('name')
        if not name or name in net_names:
            raise ValueError('missing/duplicate net name')
        net_names.add(name)
        for node in net.findall('node'):
            key = (node.get('ref'), node.get('pin'))
            if key[0] not in comps or not key[1] or key in pins:
                raise ValueError('unknown/duplicate net node')
            pins[key] = name
    defects = []
    for ref, (part, expected) in ROLES.items():
        comp = comps.get(ref)
        if comp is None:
            defects.append(f'{ref}: required actuator role absent')
            continue
        lib = comp.find('libsource')
        if lib is None or lib.get('part') != part:
            defects.append(f'{ref}: expected contract symbol {part}')
        if any(p.get('name') in ('dnp', 'exclude_from_board') for p in comp.findall('property')):
            defects.append(f'{ref}: role not fitted/on board')
        for pin, net in expected.items():
            if pins.get((ref, pin)) != net:
                defects.append(f'{ref}.{pin}: expected {net}, observed {pins.get((ref, pin))}')
    return {'verdict': 'BLOCKED' if defects else 'PRESENCE_ONLY_NOT_QUALIFIED',
            'component_count': len(comps), 'required_roles': len(ROLES),
            'present_role_count': len(set(ROLES) & set(comps)), 'defects': defects,
            'limitations': 'No load ratings, cutoff behavior, source, MCU, relief, copper or arm permission verified.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist', type=Path)
    args = parser.parse_args(argv)
    try:
        result = inspect(args.netlist)
    except (OSError, ET.ParseError, ValueError) as exc:
        print(json.dumps({'verdict': 'REFUSED', 'reason': str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result['defects'] else 0


if __name__ == '__main__':
    sys.exit(main())
