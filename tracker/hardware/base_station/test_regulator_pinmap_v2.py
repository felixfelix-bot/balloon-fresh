#!/usr/bin/env python3
"""ADR-158/ADR-161 regression: the v2 regulator must follow TI SLVSAM2E section 6.

WHAT THIS PINS. The v2 generator assigned TPS62163 pins by counting around the
package instead of reading the manufacturer table, so VIN landed on pad 1 (which
is PGND) and the switch node and feedback were displaced too. A part wired that
way is not merely suboptimal: pad 1 is the power ground, so VIN_PROT would be
shorted to ground through the exposed pad.

AUTHORITY. The expected map below is transcribed from TI SLVSAM2E, "TPS62160,
TPS62161, TPS62162, TPS62163" Section 6 Pin Functions, DSG package:

    1 PGND   power ground
    2 VIN    supply voltage
    3 EN     enable input (high = enabled)
    4 AGND   analog ground
    5 FB     feedback (fixed versions: connect to AGND)
    6 VOS    output voltage sense
    7 SW     switch node
    8 PG     power good, open drain
    9 EP     exposed thermal pad -> AGND

This is transcribed from the primary source, NOT from the generator and not from
the older legacy test. Both of those were wrong in the same direction, which is
why the defect survived a passing legacy test suite.

SCOPE. Source-level only. It reads the generator's AST and the netlist the
generator emits. It does not open a PCB, does not run DRC, and CANNOT certify a
fabricated board. A green run means the source agrees with the datasheet.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN_V2 = HERE / "gen_base_station_netlist_v2.py"

# TI SLVSAM2E §6, transcribed. Net names are this project's.
EXPECTED = {
    "1": "GND",        # PGND
    "2": "VIN_PROT",   # VIN
    "3": "REG_EN",     # EN
    "4": "GND",        # AGND
    "5": "REG_FB",     # FB -> tied to GND through R_FB1 (fixed 5 V part)
    "6": "+5V_PCBA",   # VOS -- the OUTPUT sense, not the switch node
    "7": "REG_SW",     # SW
    "8": "REG_PG",     # PG
    "9": "GND",        # exposed pad -> AGND
}


def u_reg_pads(source: Path) -> dict[str, str]:
    """Return {pad: net} for U_REG from the generator's AST."""
    tree = ast.parse(source.read_text())
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "add" and len(node.args) >= 4):
            try:
                ref = ast.literal_eval(node.args[0])
            except (ValueError, SyntaxError):
                continue
            if ref == "U_REG":
                return dict(ast.literal_eval(node.args[3]))
    raise AssertionError(f"U_REG not found in {source.name}")


class RegulatorV2PinMap(unittest.TestCase):
    def test_v2_source_matches_datasheet(self) -> None:
        """The generator's own table must agree with TI §6."""
        self.assertEqual(u_reg_pads(GEN_V2), EXPECTED)

    def test_v2_source_does_not_put_supply_on_power_ground(self) -> None:
        """Named regression for the specific defect: VIN on pad 1.

        Pad 1 is PGND. Anything other than GND there means the input supply is
        shorted to the ground plane through the exposed pad.
        """
        pads = u_reg_pads(GEN_V2)
        self.assertEqual(pads["1"], "GND",
                         "pad 1 is PGND; supplying it shorts VIN_PROT to ground")

    def test_v2_source_does_not_put_switch_node_on_sense_pin(self) -> None:
        """Pad 6 is VOS (output sense), pad 7 is SW. Swapping them breaks the loop."""
        pads = u_reg_pads(GEN_V2)
        self.assertEqual(pads["7"], "REG_SW", "pad 7 is the switch node")
        self.assertEqual(pads["6"], "+5V_PCBA", "pad 6 is the output sense")

    def test_emitted_v2_netlist_matches_datasheet(self) -> None:
        """Generate v2 into a THROWAWAY directory and check the emitted netlist.

        The generator writes next to itself, so it is run with a patched OUT path
        rather than being allowed to overwrite the committed artefact.
        """
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "v2.net"
            # Copy the generator into the throwaway dir with its output path
            # redirected, so the committed netlist is never overwritten.
            src = GEN_V2.read_text().replace(
                'OUT = os.path.join(HERE, "base_station_v2.net")',
                f'OUT = {str(out)!r}')
            self.assertIn(str(out), src, "the OUT redirect did not apply — "
                                         "the generator's output line changed")
            tmp_gen = Path(td) / "gen_v2_redirected.py"
            tmp_gen.write_text(src)
            p = subprocess.run([sys.executable, str(tmp_gen)], capture_output=True,
                               text=True, timeout=180, cwd=str(td))
            self.assertEqual(p.returncode, 0, f"generator failed:\n{p.stdout}\n{p.stderr}")
            self.assertTrue(out.exists(), "generator produced no netlist")

            text = out.read_text()
            actual: dict[str, str] = {}
            # A net block ends at a 4-space-indented ")" -- the legacy test used a
            # lookahead for exactly this; a "))" here matches nothing and would
            # make this test pass on an empty dict.
            for name, body in re.findall(
                    r'\(net \(code "[^"]*"\) \(name "([^"]+)"\)(.*?)(?=\n    \))',
                    text, re.S):
                for pin in re.findall(r'\(node \(ref "U_REG"\) \(pin "([^"]+)"\)\)', body):
                    actual[pin] = name
            self.assertTrue(actual, "parsed no U_REG nodes from the emitted netlist")
            self.assertEqual(actual, EXPECTED)

    def test_committed_v2_netlist_matches_datasheet(self) -> None:
        """The committed netlist must not disagree with its own generator.

        Regression: the committed base_station_v2.net still carried the old wrong
        pin map after the generator was fixed, because nothing checked the
        artefact that ships in the repo.
        """
        text = (HERE / "base_station_v2.net").read_text()
        actual: dict[str, str] = {}
        for name, body in re.findall(
                r'\(net \(code "[^"]*"\) \(name "([^"]+)"\)(.*?)(?=\n    \))', text, re.S):
            for pin in re.findall(r'\(node \(ref "U_REG"\) \(pin "([^"]+)"\)\)', body):
                actual[pin] = name
        self.assertTrue(actual, "parsed no U_REG nodes from the committed netlist")
        self.assertEqual(actual, EXPECTED)

    def test_known_bad_mapping_is_rejected(self) -> None:
        """Control: the old wrong table must NOT equal the expected one.

        Without this, a typo that made EXPECTED match the defect would make every
        test above pass and prove nothing.
        """
        old_defect = {"1": "VIN_PROT", "2": "GND", "3": "REG_EN", "4": "REG_FB",
                      "5": "REG_SW", "6": "+5V_PCBA", "7": "GND", "8": "REG_PG",
                      "9": "GND"}
        self.assertNotEqual(old_defect, EXPECTED)


if __name__ == "__main__":
    unittest.main(verbosity=2)
