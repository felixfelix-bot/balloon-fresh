#!/usr/bin/env python3
"""Partial operating-data ledger, NOT regulator selection or hardware readiness.

Currents are summed only within rails. LDO input current equals output current
only for the known load term; ground current remains a mandatory unknown.
--check validates bookkeeping (0), invalid data (1), unreadable input (2).
--require-complete refuses partial evidence (2). It never approves hardware.
"""
import argparse
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'docs/analysis/base-station-power-budget/budget.json'
REQUIRED_UNKNOWN = {'sx1280', 'ethernet', 'pressure', 'tracker', 'ldo_ground',
                    'indicators_pullups', 'startup_transients', 'converter_loss'}
RAILS = {'5V': 5., '3V3_MCU': 3.3, '3V3_RADIO': 3.3}


def load(path=DEFAULT):
    return json.loads(Path(path).read_text())


def validate(data):
    if data['schema_version'] != 1 or data['source_v'] != [9, 18]:
        raise ValueError('unsupported schema/source envelope')
    if data['topology'] != 'conditional_5V_to_3V3_LDO':
        raise ValueError('topology must be explicit; no silent buck/LDO substitution')
    if set(data['unresolved']) != REQUIRED_UNKNOWN:
        raise ValueError('mandatory unknown excluded or unregistered load added')
    for key, row in data['unresolved'].items():
        if row['current_a'] is not None or not row['reason'] or not row['rail']:
            raise ValueError(f'{key}: unresolved load cannot become zero or a guessed number')
    if set(data['modules']) != {'small', 'f33'}:
        raise ValueError('exactly two alternative module types required')
    for name, row in [*data['modules'].items(), ('mcu', data['mcu'])]:
        if row['rail'] != {'small': '3V3_RADIO', 'f33': '5V', 'mcu': '3V3_MCU'}[name]:
            raise ValueError(f'{name}: wrong supply for cited operating data')
        expected = {'wifi_tx', 'wifi_rx', 'startup'} if name == 'mcu' else {'433_rx', '433_tx', '2450_rx', '2450_tx', 'startup'}
        if set(row['modes']) != expected:
            raise ValueError(f'{name}: missing modes')
        for entry in row['modes'].values():
            value = entry['operating_a']
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value <= 0):
                raise ValueError('operating current must be positive finite or explicitly unknown')
            expected_class = 'unknown' if value is None else 'operating_data'
            if entry['evidence_class'] != expected_class or entry['guaranteed_max_a'] is not None:
                raise ValueError('operating data cannot be promoted to guaranteed maximum')
            if not entry['source'] or not entry['conditions']:
                raise ValueError('unsourced current')
    if data['pump'] != {'rail': 'VIN', 'continuous_design_a': 2, 'pulse_design_a': 5,
                        'pulse_ms': 10, 'measured': False,
                        'source': 'docs/adr/151-pump-rail-and-actuation-power.md §Decision'}:
        raise ValueError('pump must stay independent VIN design envelope, not buck current')


def calculate(data, populations=('small', 'small'), modes=('rx', 'tx'), mcu_mode='wifi_tx'):
    validate(data)
    if len(populations) != 2 or any(p not in data['modules'] for p in populations):
        raise ValueError('one and only one population per channel')
    if len(modes) != 2 or any(m not in ('rx', 'tx', 'startup') for m in modes):
        raise ValueError('one RX/TX/startup mode per channel')
    if mcu_mode not in data['mcu']['modes']:
        raise ValueError('unknown MCU mode')
    unknowns = list(sorted(data['unresolved']))
    rails = dict.fromkeys(RAILS, 0.)
    terms = []
    for i, (pop, mode, band) in enumerate(zip(populations, modes, ('433', '2450')), 1):
        key = 'startup' if mode == 'startup' else band + '_' + mode
        terms.append((f'ch{i}:{mode}', data['modules'][pop]['rail'], data['modules'][pop]['modes'][key]))
    terms.append(('mcu:' + mcu_mode, '3V3_MCU', data['mcu']['modes'][mcu_mode]))
    for name, rail, entry in terms:
        if entry['operating_a'] is None:
            unknowns.append(name)
        else:
            rails[rail] += entry['operating_a']
    loss = {'mcu': 1.7 * rails['3V3_MCU'], 'radio': 1.7 * rails['3V3_RADIO']}
    load_w = sum(RAILS[r] * a for r, a in rails.items())
    upstream_w = load_w + sum(loss.values())
    return dict(populations=populations, modes=modes, mcu_mode=mcu_mode,
                status='PARTIAL — not a total or guaranteed maximum',
                rail_known_a=rails, load_known_w=load_w, ldo_known_loss_w=loss,
                five_v_known_w=upstream_w, five_v_known_a=upstream_w / 5,
                five_v_total_a=None, guaranteed_max_w=None, source_total_a=None,
                unknowns=unknowns, unbounded_operating_data=[n for n, _, e in terms if e['operating_a'] is not None],
                regulator_approved=False)


def source_current(result, vin, efficiency):
    if not 9 <= vin <= 18:
        raise ValueError('source must remain 9–18 V')
    if efficiency is not None and (type(efficiency) not in (int, float) or not 0 < efficiency <= 1):
        raise ValueError('efficiency must be explicit and in (0,1]')
    return dict(vin=vin, assumed_efficiency=efficiency,
                electronics_known_a=None if efficiency is None else result['five_v_known_w'] / vin / efficiency,
                source_total_a=None, note='Partial electronics only; add independent VIN pump/valve, tracker and losses. No inferred efficiency.')


def scenarios(data):
    return [calculate(data, p, m, cpu) for p in itertools.product(('small', 'f33'), repeat=2)
            for m in itertools.product(('rx', 'tx', 'startup'), repeat=2)
            for cpu in ('wifi_tx', 'wifi_rx', 'startup')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DEFAULT)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    try:
        results = scenarios(load(args.data))
    except (OSError, json.JSONDecodeError) as exc:
        print(f'REFUSED: {exc}')
        return 2
    except (ValueError, KeyError, TypeError) as exc:
        print(f'INVALID: {exc}')
        return 1
    if args.check:
        print(f'VALID bookkeeping: {len(results)} partial scenarios; regulator approval BLOCKED')
    else:
        print(json.dumps(results, indent=2))
    return 2 if args.require_complete else 0


if __name__ == '__main__':
    raise SystemExit(main())
