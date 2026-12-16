"""The timer's TRIGGER input must be biased, not left floating when the MCU is high-Z.

THE DEFECT (measured 2026-12-16 on the exported netlist at 3bd0de21): `/CUT_LATCH_OUT`
reaches exactly two pins -- `U1.15` (the MCU pad) and `U_MONO.2` (the timer's B/TRIG input).
The only pull-down in the area, `R_FPD` (100 k), sits on `/CUT_FIRE`, which is the timer's
OUTPUT. So nothing holds the trigger at a defined level if the MCU drives it high-Z --
during reset, deep-sleep, a GPIO fault, or before firmware configures the pad.

Why that matters and is not pedantry: a floating trigger on a retriggerable monostable is
exactly the "toggling driver" case. Noise edges on an unbiased input can keep re-arming the
pulse, and the cutter is irreversible (ADR-051 s2.5). The output side already has its
pull-down; the input side is the one that must be defined for the circuit to be safe with
the MCU *absent*, which is the premise of the whole hardware-bound argument.

The assertions read the GENERATOR's emitted rows, so they hold for the registry, the
schematic and the netlist rather than for one file.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v11_cut as C  # noqa: E402

TRIGGER_NET = "/CUT_LATCH_OUT"


def rows():
    """EVERY row the generator contributes -- registry block AND the separately-emitted
    GPIO/adc rows. U1.15 lives in gpio_rows(), not in registry_rows(); reading only the
    latter made this file's first assertion fail for the wrong reason."""
    return list(C.registry_rows()) + list(C.gpio_rows())


def pins_on(net):
    """(ref, pin) pairs the generator puts on one net."""
    # gpio_rows() stores the pad as an int while registry_rows() stores it as a str;
    # normalise so a caller can compare against ("U1", "15") without caring which table
    # the pin came from. That mismatch is what made the first assertion fail.
    return {(r, str(p)) for (r, p, n, _a) in rows() if n == net}


def test_the_trigger_net_reaches_the_mcu_and_the_timer():
    """Premise: if the trigger is not this net, the rest of this file measures nothing."""
    on = pins_on(TRIGGER_NET)
    assert ("U1", "15") in on, "MCU pad 15 is no longer on %s: %s" % (TRIGGER_NET, on)
    assert ("U_MONO", "1") in on, "timer input is no longer on %s: %s" % (TRIGGER_NET, on)


def test_the_trigger_net_has_an_external_pull_down_to_ground():
    """THE DEFECT: a trigger with no bias resistor is undefined when the MCU is high-Z."""
    on = pins_on(TRIGGER_NET)
    # a pull-down shows up as a two-terminal part with ONE end here and the other on GND
    gnd_pins = {(r, str(p)) for (r, p, n, _a) in rows() if n == "GND"}
    candidates = []
    for (r, p) in on:
        if r.startswith(("U", "J")):      # only two-terminal passives can be a bias
            continue
        other = {(rr, pp) for (rr, pp) in gnd_pins if rr == r and pp != p}
        if other:
            candidates.append(r)
    assert candidates, (
        "no resistor/capacitor ties %s to GND. With the MCU high-Z the timer's TRIG input "
        "is floating, so noise edges can re-arm the pulse -- the toggling case the "
        "hardware bound exists to exclude.\n"
        "Pins currently on the net: %s" % (TRIGGER_NET, sorted(on)))


def test_the_pull_down_is_not_the_output_side_resistor():
    """Guard against the exact confusion the defect came from: R_FPD is on the OUTPUT."""
    on = pins_on(TRIGGER_NET)
    assert ("R_FPD", "1") not in on, (
        "R_FPD is the OUTPUT pull-down on /CUT_FIRE; moving it onto the trigger would "
        "leave the latch input unbiased instead. The trigger needs its own resistor.")


def test_a_pull_down_exists_on_both_sides_of_the_timer():
    """Both the input and the output need a defined level with the MCU absent."""
    fire = pins_on("/CUT_FIRE")
    assert any(r == "R_FPD" for (r, _p) in fire), \
        "the OUTPUT pull-down disappeared; that is a separate regression"
    on = pins_on(TRIGGER_NET)
    passives = {r for (r, _p) in on if not r.startswith(("U", "J"))}
    assert passives, (
        "the trigger side has no passive at all (output side has R_FPD); a part present on "
        "one side only is the asymmetry that produced this defect")
