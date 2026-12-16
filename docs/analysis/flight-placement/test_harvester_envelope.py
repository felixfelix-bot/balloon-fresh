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
    candidate = {'vin_abs_max_v': 10.0, 'vin_startup_v': 0.6, 'vin_min_v': 0.6}
    ok, reasons = mod.passes(candidate, mod.envelope())
    assert ok, reasons
    assert reasons == []


def test_the_guard_band_is_not_hidden(mod):
    """+20 % vendor figure AND +25 % guard: the worst case is 9.0 V, not 7.2 V."""
    env = mod.envelope()
    assert env['cold_array_voc_v'] == pytest.approx(7.2, abs=0.01)
    assert env['worst_case_voc_v'] == pytest.approx(9.0, abs=0.01)
