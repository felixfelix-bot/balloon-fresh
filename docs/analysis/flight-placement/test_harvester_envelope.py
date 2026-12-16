"""The harvester screen must reject a candidate, not just print numbers.

A screen that only ever says "candidate" is not a screen. These tests plant a
candidate that FAILS each requirement in turn and require the failure to be named,
plus a candidate that passes — so the two directions are both observed.

The BQ25504 case is a real one: it was the identity annotated on the placeholder
and its pin table does not match, but its INPUT range is also wrong for this array.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location(
        "harvester_envelope", HERE / "harvester_envelope.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_envelope_matches_the_recorded_array(mod):
    """6.0 V nominal from 12 x 0.5 V cells, and the cold case is above it."""
    env = mod.envelope()
    assert env['cells_in_series'] == 12
    assert env['nominal_array_voc_v'] == 6.0
    assert env['cold_array_voc_v'] > env['nominal_array_voc_v']
    assert env['worst_case_voc_v'] > env['cold_array_voc_v'], \
        "the guard band must sit ABOVE the vendor cold figure, not below it"


def test_bq25504_input_range_is_refused_for_this_array(mod):
    """BQ25504 VIN is 0.13-3.0 V: it cannot accept a 6 V nominal array.

    This is independent of the pinout mismatch already recorded — even a correctly
    wired BQ25504 would need input protection for this array, or a different
    cell topology. Naming it keeps the two defects separate.
    """
    candidate = {'vin_abs_max_v': 3.0, 'vin_startup_v': 0.33, 'vin_min_v': 0.13}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('vin_abs_max_v' in r for r in reasons), reasons


def test_a_part_that_cannot_start_below_the_floor_is_refused(mod):
    candidate = {'vin_abs_max_v': 20.0, 'vin_startup_v': 3.3, 'vin_min_v': 2.0}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('vin_startup_v' in r for r in reasons), reasons


def test_an_unverified_rating_cannot_pass(mod):
    """A memory-recalled rating is not a datasheet rating."""
    candidate = {'vin_abs_max_v': None, 'vin_startup_v': 0.33, 'vin_min_v': 0.13}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('unverified' in r for r in reasons), reasons


def test_a_conforming_candidate_passes(mod):
    """The GREEN direction: the screen must be able to say yes."""
    candidate = {'vin_abs_max_v': 10.0, 'vin_startup_v': 0.6, 'vin_min_v': 0.6,
                 'input_power_w': 1.0, 'vout_charge_max_v': 5.5}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert ok, reasons
    assert reasons == []


def test_a_part_below_the_average_input_power_is_refused(mod):
    """0.25 W cannot supply the 0.388 W average, however good its input range."""
    candidate = {'vin_abs_max_v': 19.0, 'vin_startup_v': 0.6, 'vin_min_v': 0.6,
                 'input_power_w': 0.25, 'vout_charge_max_v': 5.5}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('input_power_w' in r for r in reasons), reasons


def test_an_unverified_input_power_cannot_pass(mod):
    candidate = {'vin_abs_max_v': 19.0, 'vin_startup_v': 0.6, 'vin_min_v': 0.6,
                 'input_power_w': None, 'vout_charge_max_v': 5.5}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('input_power_w unverified' in r for r in reasons), reasons


def test_a_part_that_cannot_reach_the_5v4_bank_is_refused(mod):
    """A 5.25 V charge ceiling cannot fill a 5.4 V bank; input merit does not help."""
    candidate = {'vin_abs_max_v': 12.0, 'vin_startup_v': 0.6, 'vin_min_v': 0.6,
                 'input_power_w': 1.0, 'vout_charge_max_v': 5.25}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('vout_charge_max_v' in r for r in reasons), reasons


def test_an_unverified_bank_ceiling_cannot_pass(mod):
    candidate = {'vin_abs_max_v': 12.0, 'vin_startup_v': 0.6, 'vin_min_v': 0.6,
                 'input_power_w': 1.0, 'vout_charge_max_v': None}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert not ok
    assert any('vout_charge_max_v unverified' in r for r in reasons), reasons


def test_the_recorded_candidates_are_screened_and_only_one_passes(mod):
    """The real JSON must be consumed by the filter, and the verdict is mechanical.

    LTC3129IUD#PBF is the only candidate that clears all five fields. The others
    fail for named, datasheet reasons — the BQ25504 on input ceiling AND bank
    ceiling, SPV1050 on cold-start voltage and its 5.3 V end-of-charge, LTC3331 on
    a 3.0 V buck input minimum and 0.25 W output.
    """
    cands = mod.load_candidates(HERE / 'harvester-candidates.json')
    results = {mpn: (ok, reasons) for mpn, ok, reasons in mod.screen(cands, mod.envelope())}
    assert set(results) == {'LTC3129IUD#PBF', 'SPV1050TTR', 'LTC3331EUH#PBF', 'BQ25504'}
    assert results['LTC3129IUD#PBF'][0], results['LTC3129IUD#PBF'][1]
    for other in ('SPV1050TTR', 'LTC3331EUH#PBF', 'BQ25504'):
        ok, reasons = results[other]
        assert not ok, other
        assert reasons, other
    assert any('vin_startup_v' in r for r in results['SPV1050TTR'][1])
    assert any('vout_charge_max_v' in r for r in results['SPV1050TTR'][1])
    assert any('vin_min_v' in r for r in results['LTC3331EUH#PBF'][1])
    assert any('input_power_w' in r for r in results['LTC3331EUH#PBF'][1])
    assert any('vin_abs_max_v' in r for r in results['BQ25504'][1])
    assert any('vout_charge_max_v' in r for r in results['BQ25504'][1])


def test_every_candidate_states_a_fetched_source(mod):
    """No candidate may enter the JSON with an unfetched datasheet."""
    for c in mod.load_candidates(HERE / 'harvester-candidates.json'):
        assert c['fetched'] is True, c['mpn']
        assert c['datasheet_url'].startswith('https://'), c['mpn']
        assert c.get('source_notes'), c['mpn']


def test_the_guard_band_is_not_hidden(mod):
    """+20 % vendor figure AND +25 % guard: the worst case is 9.0 V, not 7.2 V."""
    env = mod.envelope()
    assert env['cold_array_voc_v'] == pytest.approx(7.2, abs=0.01)
    assert env['worst_case_voc_v'] == pytest.approx(9.0, abs=0.01)
