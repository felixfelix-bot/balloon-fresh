"""The cut driver must bound its own pulse width in hardware.

ADR-162. The defect is structural and readable straight out of the registry:

    U_CUT1.1  +3V3  # LE tied HIGH: transparent latch, no stored state

A transparent latch means Q follows D continuously, and D is the shared `/CUT_FIRE` net.
The decoder (`U_DEC`) selects WHICH channel via each latch's ~OE — it never bounds HOW
LONG. So the on-time is exactly the time `/CUT_FIRE` stays high, and there is no
component in the path that can end a pulse.

`v11_cut_channels.json` records this in its own words:

    "the maximum on-time: nothing in this schematic terminates a pulse. A hung MCU with
     /CUT_FIRE held high leaves exactly one channel energised indefinitely."

That is a safety defect with a measured cost, not a style issue. At the recomputed
12.579 W loop power, a stuck channel drains the 16.63 J usable bank in 1.32 s while the
nichrome is still powered.

These tests pin the *facts* that make the defect real, so that the day someone changes
the latch, the registry or the decoder map, the reasoning is re-checked rather than
assumed. They are deliberately written against the CURRENT (defective) source: a test
that asserts the defect exists fails the moment it is fixed, which is the signal to come
back here and update the ADR rather than let the note rot.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
REGISTRY = REPO / "tracker" / "hardware" / "connectivity" / "v11_pinmap.reg"
CHANNELS = REPO / "tracker" / "hardware" / "v11_cut_channels.json"


def registry_rows():
    rows = {}
    for line in REGISTRY.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2 or "." not in parts[0]:
            continue
        rows[parts[0]] = parts[1]
    return rows


@pytest.fixture(scope="module")
def rows():
    return registry_rows()


@pytest.fixture(scope="module")
def channels():
    return json.loads(CHANNELS.read_text(encoding="utf-8"))


def test_the_latch_is_transparent_which_is_why_a_pulse_has_no_end(rows):
    """LE tied to a rail = Q follows D = the pulse lasts as long as D is high."""
    for n in (1, 2, 3, 4):
        assert rows[f"U_CUT{n}.1"] in ("+3V3", "VSCAP"), \
            f"U_CUT{n} LE is {rows[f'U_CUT{n}.1']}; if it is no longer tied high the " \
            "defect has changed shape — re-read ADR-162 before trusting it"


def test_the_trigger_is_one_shared_net_so_a_hung_pin_holds_a_channel_on(rows):
    """All four latches read the SAME D net. A stuck driver pin is not per-channel."""
    data_nets = {rows[f"U_CUT{n}.3"] for n in (1, 2, 3, 4)}
    assert data_nets == {"/CUT_FIRE"}, data_nets


def test_the_decoder_selects_a_channel_but_cannot_end_a_pulse(rows):
    """~OE comes from the decoder; it is an enable, not a timer."""
    for n in (1, 2, 3, 4):
        assert rows[f"U_CUT{n}.6"] == f"/CUT_OE{n}"
    # the decoder's four outputs reach the four enables and nothing else in this map
    decoder_outputs = {rows[f"U_DEC.{pin}"] for pin in "5673"}
    assert decoder_outputs == {"/CUT_OE1", "/CUT_OE2", "/CUT_OE3", "/CUT_OE4"}


def test_no_component_in_the_drive_path_is_a_timer(rows):
    """Pin the absence: nothing between CUT_FIRE and the gate has a time constant.

    The series elements are R_G<n> (a gate resistor, 100 ohm into 630 pF = 63 ns) and the
    latch. Neither bounds a millisecond-scale pulse.
    """
    for n in (1, 2, 3, 4):
        assert rows[f"U_CUT{n}.4"] == f"/CUT_LAT{n}"
        assert rows[f"R_G{n}.1"] == f"/CUT_LAT{n}"
    # a monostable would carry R_EXT/C_EXT nets; the design has none
    assert not [key for key, net in rows.items() if re.search(r"C_EXT|R_EXT", net)], \
        "an R_EXT/C_EXT net appeared — the driver may now bound its own pulse; " \
        "re-read ADR-162 and rewrite these tests as inverted assertions"


def test_the_measured_power_makes_a_stuck_channel_a_one_second_failure(channels):
    """The number that turns 'long pulse' into 'the balloon cuts at the wrong altitude'."""
    loop_w = channels["computed"]["p_loop_w"]
    assert loop_w == pytest.approx(12.579, abs=1e-3)
    # usable bank energy per docs/analysis/wing-jettison.md s3.4
    usable_j = 16.63
    seconds_to_empty = usable_j / loop_w
    assert seconds_to_empty == pytest.approx(1.32, abs=0.01)
    assert seconds_to_empty < 2.0, (
        "if a stuck channel no longer empties the bank in ~1 s, the severity argument in "
        "ADR-162 needs revisiting"
    )


def test_the_record_still_admits_the_gap(channels):
    """The JSON is the primary source for the gap. If this list is emptied, the ADR's
    premise has moved and the file should say so."""
    not_proven = channels["serialisation"]["firmware_contract"]["not_proven_by_hardware"]
    joined = " ".join(not_proven).lower()
    assert "terminates a pulse" in joined, not_proven
    assert "indefinitely" in joined, not_proven


def test_the_nominal_pulse_is_two_hundred_twenty_milliseconds(channels):
    """The width the monostable must reproduce. With shunt and FET in the loop this is
    219.94 ms, not the 193 ms ADR-051 records without them."""
    computed = channels["computed"]
    assert computed["r_loop_ohm"] == pytest.approx(2.318, abs=1e-3)
    assert computed["t_cut_s"] == pytest.approx(0.21994, abs=1e-4)
