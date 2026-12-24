"""A pin cannot be both wired and unassigned.

Measured on master `71cda351` (2026-12-12).  `connectivity/v11_pinmap.reg` carries the
v11 SCOPE ITEM 3 block near the bottom of the file which assigns three cut controls:

    U1.15  /CUT_FIRE      (line 487)
    U1.26  /CUT_A1        (line 489)
    U1.35  /CUT_A0        (line 488)

but the original pin-enumeration block near the top still says:

    U1.15  UNASSIGNED     (line 47)
    U1.26  UNASSIGNED     (line 58)
    U1.35  UNASSIGNED     (line 67)

`v10_read_registry()` appended the net AND the no-connect entry for all three, so the
registry reported **51** UNASSIGNED pins where the true count is **48**, and the sheet
header repeated that inflated number.  Nothing failed — the two statements simply
coexisted, and any consumer that asks "is this pin unassigned?" got a wrong answer for
three live cut-control pins.

The schematic itself was *not* visibly broken: the net branch takes precedence over the
no-connect branch, so those pins carried `CUT_FIRE`/`CUT_A0`/`CUT_A1` labels regardless.
That silent precedence is the hazard, not a rendering defect — it means the sheet cannot
show a contradiction, so the contradiction has to be refused at the parser instead.

The guard is the point: a registry that says two contradictory things about one pin
must be refused, naming both source lines, rather than silently resolved either way.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCH_DIR = REPO / "tracker" / "hardware" / "schematics" / "flight_board"
V11_REG = REPO / "tracker" / "hardware" / "connectivity" / "v11_pinmap.reg"
V10_REG = REPO / "tracker" / "hardware" / "connectivity" / "v10_pinmap.reg"


@pytest.fixture(scope="module")
def builder():
    sys.path.insert(0, str(SCH_DIR))
    try:
        yield importlib.import_module("build_flight_sch")
    finally:
        sys.path.remove(str(SCH_DIR))


def write_registry(tmp_path, lines):
    p = tmp_path / "pins.reg"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_a_pin_that_is_both_wired_and_unassigned_is_refused(tmp_path, builder):
    """The one statement that must never pass: wired AND unassigned, same pin."""
    p = write_registry(tmp_path, [
        "U1.15  UNASSIGNED  # SEE connectivity/OPEN-ITEMS.md",
        "U1.16  /SPI_MOSI   # elsewhere",
        "U1.15  /CUT_FIRE   # assigned by the scope block below",
    ])
    with pytest.raises(ValueError) as excinfo:
        builder.v10_read_registry(p)
    message = str(excinfo.value)
    assert "U1.15" in message, message
    assert "line 1" in message and "line 3" in message, message
    # Both spellings are named, so the reader can see what contradicts what.
    assert "UNASSIGNED" in message and "/CUT_FIRE" in message, message


def test_two_different_nets_on_one_pin_are_refused(tmp_path, builder):
    """Same rule, without the UNASSIGNED spelling: one pin, two live nets."""
    p = write_registry(tmp_path, [
        "U3.6  /U3_CS_N",
        "U3.6  /SPI1_NSS",
    ])
    with pytest.raises(ValueError) as excinfo:
        builder.v10_read_registry(p)
    assert "U3.6" in str(excinfo.value)


def test_repeating_the_same_no_net_spelling_is_not_a_contradiction(tmp_path, builder):
    """`NC` and `UNASSIGNED` are the same fact. Repeating it must not be a defect,
    or every annotated registry trips the guard on its own comments."""
    p = write_registry(tmp_path, [
        "U3.9  NC          # antenna kept open",
        "U3.9  UNASSIGNED  # restated in a later block",
    ])
    nets, netless = builder.v10_read_registry(p)
    assert nets == []
    assert [(ref, pin) for ref, pin, _ in netless] == [("U3", "9")]


def test_repeating_the_same_net_is_not_a_contradiction(tmp_path, builder):
    """A net restated for emphasis is one net with one set of nodes, not two."""
    p = write_registry(tmp_path, [
        "U1.24  /U3_BUSY",
        "U1.24  /U3_BUSY",
        "U3.7   /U3_BUSY",
    ])
    nets, netless = builder.v10_read_registry(p)
    assert netless == []
    assert len(nets) == 1
    assert nets[0][0] == "/U3_BUSY"
    assert nets[0][1] == [("U1", "24"), ("U3", "7")]


def test_the_real_v11_registry_states_each_pin_once(builder):
    """The shipped registry must survive its own guard."""
    nets, netless = builder.v10_read_registry(V11_REG)
    assert len(nets) == 91
    assert len(netless) == 48, "48 is the count the sheet header states"


def test_the_cut_controls_are_nets_and_not_no_connects(builder):
    """The three pins the duplicate rows used to double-count.

    They are real nets in v11 SCOPE ITEM 3.  Being listed as UNASSIGNED as well made
    the registry report 51 open pins instead of 48, and made a "is this pin free?"
    query answer yes for a pin that drives the cut latch.
    """
    nets, netless = builder.v10_read_registry(V11_REG)
    by_name = {name: nodes for name, nodes, _ in nets}
    for net, pin in (("/CUT_FIRE", "15"), ("/CUT_A1", "26"), ("/CUT_A0", "35")):
        assert net in by_name, f"{net} is assigned by the scope block"
        assert ("U1", pin) in by_name[net], f"{net} must still reach U1.{pin}"
        assert ("U1", pin) not in {(ref, p) for ref, p, _ in netless}, \
            f"U1.{pin} is wired to {net}; it cannot also be a no-connect"


def test_the_v10_registry_still_parses(builder):
    """The guard must not reject the older board it was not written for."""
    nets, netless = builder.v10_read_registry(V10_REG)
    assert nets and netless is not None
