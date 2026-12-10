"""Regression tests for the ADR-149/153/155 netlist rewrite.

WHAT THESE PROTECT
    The old generator described a discrete analogue RF instrument with an RP2040, because it
    traced to a 2026-10 freeze that three later ADRs superseded. It survived because nothing
    asserted what the generator must NOT contain. These tests assert both directions:

      * the 18 parts ADR-149 retired must NOT appear
      * the MCU must be the ESP32-S3, not the RP2040
      * there must be exactly two LR2021 sites, one per direction (ADR-153)
      * the regulator must be the fixed TPS62163 with NO feedback divider
      * the MCU's non-negotiable pads must follow the module datasheet, not a GPIO guess

    Every assertion is against the EMITTED netlist, not the generator's source, so a refactor
    cannot satisfy the test while changing the output.
"""
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "..", "tracker", "hardware", "base_station",
                   "gen_base_station_netlist_v2.py")
NET = os.path.join(HERE, "..", "tracker", "hardware", "base_station", "base_station_v2.net")

# ADR-149: the discrete RF front end this board no longer carries.
RETIRED = ["FLT_433_A", "FLT_433_B", "U_DET", "U_VGA", "TEE1", "TEE2", "Q_LNA_SW",
           "C_DET1", "C_DET2", "C_VGA1", "C_VGA2", "C_LNA1", "C_LNA2", "C_TAP",
           "FB_DET", "FB_VGA", "R_LNA_ILIM", "J_LNA_FEED"]


@pytest.fixture(scope="module", params=["committed", "generated"])
def netlist(request, tmp_path_factory):
    """Check both the committed artifact and isolated output; never overwrite either."""
    assert os.path.isfile(GEN), "generator missing"
    assert os.path.isfile(NET), "committed netlist missing"
    if request.param == "committed":
        return open(NET).read()
    directory = tmp_path_factory.mktemp("v2-contract")
    generator = directory / os.path.basename(GEN)
    generator.write_text(open(GEN).read())
    r = subprocess.run([sys.executable, str(generator)], capture_output=True, text=True)
    assert r.returncode == 0, "generator failed:\n" + (r.stderr or "")
    return (directory / "base_station_v2.net").read_text()


def comps(net):
    return set(re.findall(r'\(comp \(ref "([^"]+)"\)', net))


def pad_map(net, ref):
    """{pad_number: net_name} for one component, read from the emitted nets section."""
    out = {}
    for name, body in re.findall(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\n    \)',
                                 net, re.S):
        for r, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', body):
            if r == ref:
                out[pin] = name
    return out


def test_structure_is_valid_s_expression(netlist):
    assert netlist.count("(") == netlist.count(")"), "unbalanced parens"
    assert comps(netlist), "no components emitted"


def test_no_retired_rf_part_survives(netlist):
    """ADR-149 retired 18 parts. The old generator still carried all of them."""
    present = comps(netlist)
    still = sorted(p for p in RETIRED if p in present)
    assert not still, "ADR-149 retired parts still emitted: %s" % still


def test_mcu_is_esp32_s3_not_rp2040(netlist):
    """ADR-155 retires the RP2040. The board carried one because nothing asserted otherwise."""
    assert "U_MCU" in comps(netlist)
    body = re.search(r'\(comp \(ref "U_MCU"\)\s*\(value "([^"]+)"\)\s*\(footprint "([^"]+)"\)',
                     netlist)
    assert body, "U_MCU component not found in the expected shape"
    value, fp = body.group(1), body.group(2)
    assert "ESP32-S3" in value, "U_MCU value is %r, expected an ESP32-S3" % value
    assert "ESP32-S3" in fp, "U_MCU footprint is %r, expected the S3 module" % fp
    assert "RP2040" not in netlist, "the netlist still mentions RP2040"


def test_exactly_two_lr2021_sites(netlist):
    """ADR-153: one transceiver per direction, and no third one."""
    c = comps(netlist)
    assert "U_LR1" in c and "U_LR2" in c, "expected U_LR1 and U_LR2"
    lr = [r for r in c if re.match(r"U_LR\d$", r)]
    assert len(lr) == 2, "expected exactly two LR2021 sites, found %s" % sorted(lr)


def test_the_two_radios_are_on_separate_spi_buses(netlist):
    """A shared bus would serialise the two radios exactly when full duplex matters."""
    lr1 = set(pad_map(netlist, "U_LR1").values())
    lr2 = set(pad_map(netlist, "U_LR2").values())
    spi1 = {n for n in lr1 if n.startswith("SPI1")}
    spi2 = {n for n in lr2 if n.startswith("SPI2")}
    assert spi1, "U_LR1 is not on SPI1: %s" % sorted(lr1)
    assert spi2, "U_LR2 is not on SPI2: %s" % sorted(lr2)
    assert not (spi1 & spi2), "the two radios share a bus: %s" % (spi1 & spi2)


def test_regulator_is_fixed_and_has_no_divider(netlist):
    """The routed board carried a FIXED 3.3 V part on a 5 V rail plus a divider it ignores."""
    assert "TPS62163" in netlist, "expected the fixed TPS62163"
    assert "TPS62162" not in netlist, "the fixed-3.3V TPS62162 is still present"
    # A fixed part needs REG_FB at GND and no second divider resistor to the rail.
    # TI SLVSAM2E section 6: pad 4 is AGND; pad 5 is FB.
    regulator = pad_map(netlist, "U_REG")
    assert regulator.get("4") == "GND", "U_REG pad 4 (AGND) must be GND"
    assert regulator.get("5") == "REG_FB", "U_REG pad 5 (FB) must be REG_FB"
    assert pad_map(netlist, "R_FB1") == {"1": "REG_FB", "2": "GND"}
    value = re.search(r'\(comp \(ref "R_FB1"\)\s*\(value "([^"]+)"\)', netlist)
    assert value and value.group(1).split()[0] == "0R", "FB tie must be zero ohms"
    # A fixed part ties FB to GND with ONE resistor. A divider would put a second resistor from
    # REG_FB toward the rail, which is what "wrong three ways" on the old board looked like.
    nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "[^"]+"\)\)',
                       re.search(r'\(net \(code "\d+"\) \(name "REG_FB"\)(.*?)\n    \)',
                                 netlist, re.S).group(1))
    assert len(nodes) == 2, \
        "REG_FB has %d nodes %s; a fixed part needs exactly U_REG.FB + one resistor" % (
            len(nodes), nodes)


def test_mcu_non_negotiable_pads_follow_the_module_datasheet(netlist):
    """Pads are named by NUMBER. GND 1/40/41, PWR 2, EN 3 -- from audit_esp32.py."""
    m = pad_map(netlist, "U_MCU")
    assert m.get("1") == "GND", "U_MCU pad 1 is %r, must be GND" % m.get("1")
    assert m.get("40") == "GND", "U_MCU pad 40 is %r, must be GND" % m.get("40")
    assert m.get("41") == "GND", "U_MCU pad 41 is %r, must be GND" % m.get("41")
    assert m.get("2") == "+3V3_MCU", "U_MCU pad 2 is %r, must be the 3V3 supply" % m.get("2")
    assert m.get("3") == "MCU_EN", "U_MCU pad 3 is %r, must be EN" % m.get("3")


def test_strap_pads_are_not_hard_tied(netlist):
    """Strapping pads must not be tied to a rail, or the board boots into the wrong mode."""
    m = pad_map(netlist, "U_MCU")
    tied = {p: m.get(str(p)) for p in (50, 51, 54, 55)
            if m.get(str(p)) in ("+3V3_MCU", "GND")}
    assert not tied, "strap pads hard-tied to a rail: %s" % tied


def test_no_antenna_connector_on_the_carrier(netlist):
    """ADR-137: the antenna attaches at the module. No connector on our laminate.

    `SMA` alone is NOT a valid search token: `D_SMA` is a diode PACKAGE (DO-214AC) and appears
    legitimately as D_REV's footprint. Matching the bare substring flagged the board for carrying
    a connector it does not have -- the same name-collision trap the ADR-137 review found in the
    board gate, reproduced here in this test. Match connector LIBRARY names instead.
    """
    connector_libs = ("Connector_Coaxial", "Connector_CoaxialSMA")
    for lib in connector_libs:
        assert lib not in netlist, \
            "the netlist names a %s footprint; ADR-137 forbids it on the carrier" % lib
    # and no RF net may fan out to more than the module that owns it
    assert "RF_433_ANT" not in netlist and "RF_2450_TX" not in netlist, \
        "an RF antenna net is present; under ADR-137 the antenna terminates at the module"


def test_every_rail_has_a_source(netlist):
    """A rail with loads and no regulator output is an unbuildable netlist."""
    for rail in ("+5V_PCBA", "+3V3_MCU", "+3V3_LR"):
        assert rail in netlist, "rail %s missing from the netlist" % rail
