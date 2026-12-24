"""A control net with a numbered suffix is still a control net.

Measured 2026-12-13 on the minimum-relay flight variant
(`tracker/hardware/schematics/flight_board/minimum-relay/v11_minimum_relay.net`,
99 components, 333 connected nodes).  Dropping the E28 site left SIX single-node
control nets on the MCU:

    /E28_CS_N     U1.10      caught
    /E28_BUSY     U1.31      caught
    /E28_RESET_N  U1.32      caught
    /E28_DIO1     U1.33      MISSED
    /E28_DIO2     U1.11      MISSED
    /E28_DIO3     U1.34      MISSED

The rule splits a net name into segments and asks whether any segment is in
`CONTROL_SEGMENTS`.  `'/E28_DIO1'` splits to `{'E28', 'DIO1'}` -- and `'DIO'` is in the
set while `'DIO1'` is not.  So the three numbered DIO lines were never tested, and the
gate reported 11 defects where the true count is 14.

This is the same defect class the rule exists to catch, reached through the name
instead of through the wiring: a radio control line that leaves the MCU and stops.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
GATE = REPO / "tracker" / "hardware" / "netlist_pad_map.py"


def load_gate():
    spec = importlib.util.spec_from_file_location("netlist_pad_map_under_test", GATE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def gate():
    if not GATE.exists():
        pytest.fail(f"{GATE} does not exist; there is no rule to test")
    return load_gate()


def gaps(gate, net_nodes):
    problems = []
    gate.control_endpoint_gaps(net_nodes, {'U1', 'U_MCU'}, problems)
    return problems


def test_numbered_dio_net_with_one_node_is_reported(gate):
    """The exact three nets the old token match skipped."""
    net_nodes = {
        '/E28_DIO1': [('U1', '33')],
        '/E28_DIO2': [('U1', '11')],
        '/E28_DIO3': [('U1', '34')],
    }
    reported = gaps(gate, net_nodes)
    assert len(reported) == 3, reported
    for number in (1, 2, 3):
        assert any(f'/E28_DIO{number}' in item for item in reported), reported


def test_unnumbered_control_names_are_still_reported(gate):
    """The names that already worked must keep working -- no regression."""
    net_nodes = {
        '/U_C_CS_N': [('U_C', '6')],
        '/U_C_BUSY': [('U_C', '7')],
        '/U_C_RESET_N': [('U_C', '14')],
        '/U_C_IRQ': [('U_C', '15')],
    }
    assert len(gaps(gate, net_nodes)) == 4


def test_a_numbered_control_net_with_two_nodes_is_not_reported(gate):
    """The rule stays narrow: a control net with a peer is ordinary wiring,
    even when a series element means the peer is not the MCU."""
    net_nodes = {
        '/E28_DIO1': [('U1', '33'), ('R_SER1', '1')],
        '/E28_DIO2': [('U1', '11'), ('U_SOMETHING', '4')],
    }
    assert gaps(gate, net_nodes) == []


def test_a_numbered_non_control_net_is_not_reported(gate):
    """Numbering must not drag unrelated nets in. `SPI1_MOSI`, `CUT_A0` and
    `W1_SOLAR_P` are not control-class and have no peer here."""
    net_nodes = {
        '/SPI1_MOSI': [('U1', '8')],
        '/CUT_A0': [('U1', '35')],
        '/W1_SOLAR_P': [('U1', '99')],
        '/GNSS_TX': [('U1', '36')],
    }
    assert gaps(gate, net_nodes) == []


def test_a_net_ending_at_a_pullup_is_still_not_reported(gate):
    """The rule's stated limit, asserted so a future change does not silently
    claim to cover it: module control pad -> pull-up only is two nodes, so this
    rule stays quiet."""
    net_nodes = {'/U_C_CS_N': [('U_C', '6'), ('R_PU9', '1')]}
    assert gaps(gate, net_nodes) == []
