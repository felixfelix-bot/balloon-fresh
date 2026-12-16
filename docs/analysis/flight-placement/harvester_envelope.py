#!/usr/bin/env python3
"""Derive the harvester's required input envelope from measured cells.

This replaces the open question in `converter-reservation.md` ("specify the external
panel's connector-level input envelope") with the numbers the repository ALREADY
holds. The inputs are:

  cell count and topology   ADR-049 / wing: 12 cells in series across 4 wings
  per-cell open-circuit V   0.5 V (poly-Si, operator's cells)
  cold multiplier           +20 % voltage at -55 C full sun (QRP Labs U4B manual)
  measured cell mass        0.440 g small / 1.382 g large (operator's balance)

What the repository does NOT hold is a measured temperature coefficient for these
specific cells, so the cold case is computed with a stated guard band rather than
presented as a measurement. That distinction is the point of this file.

Run:  /usr/bin/python3 docs/analysis/flight-placement/harvester_envelope.py
"""

from __future__ import annotations

# --- inputs, each with its authority ---------------------------------------------
CELLS_IN_SERIES = 12          # ADR-049 wing topology, 3 cells/wing x 4 wings
VOC_PER_CELL_V = 0.5          # poly-Si bare cell, nominal
COLD_VOLTAGE_MULTIPLIER = 1.20  # QRP Labs U4B manual: -55 C full sun, up to +20 %

# Guard band on the cold case. The +20 % figure is a vendor statement about a
# DIFFERENT cell (the U4B's), not a datasheet number for the operator's poly-Si.
# A silicon cell's Voc falls roughly 2.2 mV/K/cell, so the 0.5 V -> 0.6 V step at
# -55 C is consistent with ~-2 mV/K; the residual uncertainty is the cell's own
# coefficient, which has not been measured. +25 % is applied ON TOP of the +20 %
# as the number a converter's absolute maximum must clear.
GUARD_MULTIPLIER = 1.25

# Loaded/startup floor. The bank is the energy buffer (no battery), and ADR-051
# requires the cut to work down to ~3.0 V, so the harvester must START below the
# voltage the array can actually deliver while charging a partly-empty bank.
STARTUP_FLOOR_V = 2.60        # conservative floor under load, needs measurement
LOADED_FLOOR_V = 2.60         # same assumption until measured on a wing

AVERAGE_INPUT_W = 0.388       # repo average array power (pico-balloon-solar-survey)
PEAK_RADIO_W = 6.15           # radio peak; carried by the bank, NOT by the array

# Charge target: 2 x 2.7 V supercapacitors in series = 5.4 V (ADR-006 / ADR-047),
# no battery (ADR-051 s2.5). A part whose charging output cannot be set AT or ABOVE
# 5.4 V cannot fill this bank, however well it handles the input side.
BANK_TARGET_V = 5.4


def envelope():
    nominal_voc = CELLS_IN_SERIES * VOC_PER_CELL_V
    cold_voc = nominal_voc * COLD_VOLTAGE_MULTIPLIER
    worst_voc = cold_voc * GUARD_MULTIPLIER
    return {
        'cells_in_series': CELLS_IN_SERIES,
        'nominal_array_voc_v': round(nominal_voc, 3),
        'cold_array_voc_v': round(cold_voc, 3),
        'worst_case_voc_v': round(worst_voc, 3),
        'startup_floor_v': STARTUP_FLOOR_V,
        'loaded_floor_v': LOADED_FLOOR_V,
        'average_input_w': AVERAGE_INPUT_W,
        'peak_handled_by_bank_w': PEAK_RADIO_W,
        'bank_target_v': BANK_TARGET_V,
    }


# --- the filter every candidate must pass ---------------------------------------
REQUIREMENTS = {
    'vin_absolute_max_v': '>= worst_case_voc_v',   # 9.0 V
    'vin_startup_v': '<= startup_floor_v',         # <= 2.6 V
    'vin_operating_min_v': '<= loaded_floor_v',    # <= 2.6 V
    'input_power_w': '>= average_input_w',          # 0.388 W
    'vout_charge_max_v': '>= bank_target_v',        # >= 5.4 V, battery-free bank
}


def passes(part: dict, env: dict) -> tuple[bool, list[str]]:
    """Screen a candidate against the envelope. Every failing field is named.

    A candidate with an UNVERIFIED field cannot pass: the whole point of this
    screen is that a memory-recalled rating is not a datasheet rating.
    """
    reasons = []
    if part.get('vin_abs_max_v') is None:
        reasons.append('vin_abs_max_v unverified')
    elif part['vin_abs_max_v'] < env['worst_case_voc_v']:
        reasons.append(
            f"vin_abs_max_v {part['vin_abs_max_v']} V < worst-case Voc "
            f"{env['worst_case_voc_v']} V")
    if part.get('vin_startup_v') is None:
        reasons.append('vin_startup_v unverified')
    elif part['vin_startup_v'] > env['startup_floor_v']:
        reasons.append(
            f"vin_startup_v {part['vin_startup_v']} V > startup floor "
            f"{env['startup_floor_v']} V")
    if part.get('vin_min_v') is None:
        reasons.append('vin_min_v unverified')
    elif part['vin_min_v'] > env['loaded_floor_v']:
        reasons.append(
            f"vin_min_v {part['vin_min_v']} V > loaded floor "
            f"{env['loaded_floor_v']} V")
    if part.get('input_power_w') is None:
        reasons.append('input_power_w unverified')
    elif part['input_power_w'] < env['average_input_w']:
        reasons.append(
            f"input_power_w {part['input_power_w']} W < average input "
            f"{env['average_input_w']} W")
    if part.get('vout_charge_max_v') is None:
        reasons.append('vout_charge_max_v unverified')
    elif part['vout_charge_max_v'] < env['bank_target_v']:
        reasons.append(
            f"vout_charge_max_v {part['vout_charge_max_v']} V < bank target "
            f"{env['bank_target_v']} V")
    return (not reasons, reasons)


def load_candidates(path) -> list[dict]:
    """Read the candidate list. Kept dumb on purpose: no defaults, no filling in.

    A missing key must surface as `unverified` in passes(), so this loader does not
    add or coerce any rating.
    """
    import json
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)['candidates']


def screen(candidates: list[dict], env: dict) -> list[tuple[str, bool, list[str]]]:
    return [(c.get('mpn', '<unnamed>'),) + passes(c, env) for c in candidates]


def main() -> int:
    if CELLS_IN_SERIES * VOC_PER_CELL_V != 6.0:
        raise SystemExit('nominal array voltage drifted from 6.0 V; re-read the array record')
    env = envelope()
    print('harvester input envelope (derived, not measured):')
    for k, v in env.items():
        print(f'  {k:28s} {v}')
    print('\nrequirements:')
    for k, v in REQUIREMENTS.items():
        print(f'  {k:28s} {v}')
    print('\ncandidates (docs/analysis/flight-placement/harvester-candidates.json):')
    import pathlib
    cand_path = pathlib.Path(__file__).resolve().parent / 'harvester-candidates.json'
    if cand_path.exists():
        for mpn, ok, reasons in screen(load_candidates(cand_path), env):
            verdict = 'PASS' if ok else 'REFUSED'
            print(f'  {mpn:20s} {verdict}')
            for r in reasons:
                print(f'      - {r}')
    else:
        print('  (no candidate file present)')
    print('\nNOTE: startup_floor_v and loaded_floor_v are ASSUMPTIONS pending a '
          'wing measurement under load. worst_case_voc_v carries a stated guard '
          'band on a vendor figure for a different cell. A PASS here is an input/'
          'output-ENVELOPE pass only: it is not a fit, BOM or order-readiness '
          'claim, and it does not prove the part manages a supercapacitor bank.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
