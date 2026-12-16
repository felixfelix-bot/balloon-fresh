"""G16 -- the on-time bound must be REACHABLE, not merely declared.

The defect this guards is precise and was measured on 2026-12-15: `registry_rows()`
declared twelve pins for U_MONO / R_TW / C_TW, but `shared_rows()` filtered those
refs out, so `registry_block()` never emitted them. The schematic therefore placed
three symbols with no nets at all, and the netlist export showed `/CUT_LATCH_OUT`
reaching `U1.15` and nothing else. Three ERC classes appeared (missing_power_pin,
missing_unit, pin_not_connected) while every existing gate still passed -- because
every existing gate asks about the RECORD, and the record was fine.

A part that is placed but unwired is worse than an absent one: it looks like a fix
in a schematic review and does nothing in copper.

These tests read the GENERATOR'S OUTPUT and the EXPORTED NETLIST, not the record.
"""
import os
import re
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
REG = os.path.join(HERE, "connectivity", "v11_pinmap.reg")
NET = os.path.join(HERE, "schematics", "flight_board", "v11_flight.net")

sys.path.insert(0, HERE)
import build_v11_cut as C  # noqa: E402

TIMER_REFS = ("U_MONO", "R_SET", "R_MDIV1", "R_MDIV2", "C_MONO")


def declared_timer_pins():
    """Every (ref, pin) the record declares for the timer, from the generator."""
    return {(r, p) for (r, p, _n, _a) in C.registry_rows() if r in TIMER_REFS}


def test_g16_1_declares_the_expected_timer_pins():
    pins = declared_timer_pins()
    assert len(pins) == 14, "expected 14 declared timer pins, got %d: %s" % (
        len(pins), sorted(pins))
    for ref, count in (("U_MONO", 6), ("R_SET", 2), ("R_MDIV1", 2), ("R_MDIV2", 2), ("C_MONO", 2)):
        got = {p for (r, p) in pins if r == ref}
        assert len(got) == count, "%s declared %d pins, expected %d" % (
            ref, len(got), count)


def test_g16_2_every_declared_timer_pin_reaches_the_registry_block():
    """The regression that was actually broken: declared but never emitted."""
    block = C.registry_block()
    lines = block.splitlines()
    missing = []
    for (ref, pin) in sorted(declared_timer_pins()):
        needle = "%s.%s " % (ref, pin)
        if not any(line.startswith(needle) or line.startswith(needle.rstrip())
                   for line in lines):
            missing.append("%s.%s" % (ref, pin))
    assert not missing, (
        "declared timer pins absent from the emitted registry block: %s\n"
        "a pin the record declares but the generator drops is an unwired part, "
        "not a safety feature" % missing)


def test_g16_3_the_shipped_registry_carries_them_too():
    """Guards the file the schematic generator actually reads."""
    txt = open(REG, encoding="utf-8").read()
    body = txt[txt.index(C.BEGIN_MARK):txt.index(C.END_MARK)]
    missing = ["%s.%s" % (r, p) for (r, p) in sorted(declared_timer_pins())
               if not re.search(r"^%s\.%s\s" % (re.escape(r), p), body, re.M)]
    assert not missing, "shipped v11_pinmap.reg is missing: %s" % missing


def test_g16_4_the_netlist_shows_the_timer_in_the_chain():
    """END-TO-END: the exported netlist must show MCU -> timer -> latch D.

    If this file is stale the test says so rather than passing silently on absence.
    """
    assert os.path.exists(NET), "no netlist at %s" % NET
    txt = open(NET, encoding="utf-8").read()

    def nodes_of(net):
        """Nodes of one net. The export puts each node on its own indented line,
        so this scans lines after the net header until the next net begins."""
        lines = txt.splitlines()
        start = None
        for i, line in enumerate(lines):
            if '(name "%s")' % net in line and "(net (code" in line:
                start = i + 1
                break
        if start is None:
            return set()
        taken = set()
        for line in lines[start:]:
            if "(net (code" in line:
                break
            taken |= set(re.findall(
                r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', line))
        return taken

    trigger = nodes_of("/CUT_LATCH_OUT")
    fire = nodes_of("/CUT_FIRE")
    assert ("U1", "15") in trigger, "MCU pad 15 not on /CUT_LATCH_OUT: %s" % trigger
    assert ("U_MONO", "1") in trigger, (
        "U_MONO.2 is not on /CUT_LATCH_OUT, so the timer is not in the chain: %s"
        % trigger)
    assert ("U_MONO", "6") in fire, (
        "U_MONO.5 is not driving /CUT_FIRE, so the latch D is still fed by the raw "
        "MCU pin: %s" % fire)
    latches = {r for (r, p) in fire if r.startswith("U_CUT")}
    assert latches == {"U_CUT1", "U_CUT2", "U_CUT3", "U_CUT4"}, (
        "all four latch D pins must sit on /CUT_FIRE, got %s" % sorted(latches))
    assert ("U1", "15") not in fire, (
        "MCU pad 15 still reaches /CUT_FIRE directly, bypassing the timer")


def test_g16_5_an_absent_timer_column_is_detectable():
    """POSITIVE CONTROL: if the filter is restored, this suite must fail.

    Proves the G16 tests are not vacuous -- they fail on the known-bad generator.
    """
    real = C.shared_rows
    try:
        C.shared_rows = lambda: (r for r in real() if r[0] not in TIMER_REFS)
        try:
            test_g16_2_every_declared_timer_pin_reaches_the_registry_block()
        except AssertionError:
            return  # good: the check can fail on the known-bad generator
        raise AssertionError(
            "restoring the old filter did NOT break the registry test -- the test "
            "is vacuous")
    finally:
        C.shared_rows = real
