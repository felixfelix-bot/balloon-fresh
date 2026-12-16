"""The timer's own description must not overstate what the part does.

Measured 2026-12-16 against TI SCES586E. `build_v11_cut.py` annotated U_MONO as

    "retriggerable monostable ... a hung MCU holding /CUT_LATCH_OUT high produces
     AT MOST one tw pulse per edge instead of an indefinite one"

The first clause and the last clause contradict each other, and the datasheet settles
which is true. SN74LVC1G123 Rev E, Features:

    "Retriggerable for Very Long Output Pulses, Up to 100% Duty Cycle"

So a HELD-HIGH input is bounded (it presents no new edge, so the pulse ends after tw),
but a TOGGLING input retriggers and can hold Q high indefinitely at 100 % duty cycle.
An MCU that resets in a loop, or firmware that retries, is exactly a toggling driver.

This is not a wording nit. ADR-162 §Decision requires a *non-retriggerable* part for the
cut path precisely so a firmware retry loop cannot extend the pulse. This part does not
meet that requirement, and the description that said it did is the kind of claim a
schematic reviewer would trust.

These tests pin the honest statement so the description cannot drift back.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(HERE, "build_v11_cut.py")


def monostable_description():
    """The U_MONO component's description string, straight from the generator."""
    src = open(BUILDER, encoding="utf-8").read()
    start = src.index('("U_MONO"')
    end = src.index('("R_TW"', start)
    block = src[start:end]
    return " ".join(re.findall(r'"([^"]*)"', block))


def test_description_does_not_claim_a_single_pulse_per_edge():
    """'AT MOST one tw pulse per edge' is false for a retriggerable part."""
    text = monostable_description()
    assert "AT MOST one tw pulse per edge" not in text, (
        "the description still claims one pulse per edge; SN74LVC1G123 is retriggerable "
        "to 100 % duty cycle, so a toggling driver extends it")


def test_description_names_the_retrigger_limit():
    """The gap must be stated, not omitted."""
    text = monostable_description().lower()
    assert "retriggerable" in text, "the part's retriggerable nature must be named"
    assert "toggl" in text, (
        "the description must distinguish a HELD-HIGH input (bounded) from a TOGGLING "
        "input (unbounded), because only the first is closed by this part")


def test_description_still_claims_the_held_high_bound():
    """The real, defensible property must survive the correction."""
    text = monostable_description().lower()
    assert "held" in text or "stuck" in text, (
        "a held-high input IS bounded by this part and that must stay claimed")


def test_registry_notes_do_not_promise_an_unbounded_bound():
    """The same false claim lived on all four latch D-pin notes, not just the part blurb.

    A reviewer who reads the PIN comment rather than the component description gets the
    same wrong safety property. Fixing one copy and leaving four is how a correction rots.
    """
    src = open(BUILDER, encoding="utf-8").read()
    assert "no channel can be held on longer than tw" not in src, (
        "the latch D-pin note still promises a bound the retriggerable part cannot give")
    assert "PARTIAL bound only" in src, (
        "the pin note must state that only the held-high case is bounded")
