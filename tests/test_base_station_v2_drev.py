"""D_REV source-connectivity gate, not power/PCB qualification.

Independent authority: KiCad Diode:SS34 extends SB120 (1=K, 2=A),
Diode_SMD:D_SMA cathode bar on pad-1 side. See docs/analysis/drev-v2/REPORT.md.
No generator constants are imported as an oracle; generation runs in isolation.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "tracker/hardware/base_station"
EXPECTED = {"1": "VIN_PROT", "2": "VIN_RAW"}


def check_drev(text):
    identities = re.findall(
        r'\(comp \(ref "D_REV"\)\s*\(value "([^"]+)"\)\s*\(footprint "([^"]+)"\)', text)
    assert identities == [("SS34 reverse protection", "Diode_SMD:D_SMA")], identities
    pins = {}
    for name, body in re.findall(
            r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\n    \)', text, re.S):
        for pin in re.findall(r'\(node \(ref "D_REV"\) \(pin "([^"]+)"\)\)', body):
            assert pin not in pins, f"duplicate D_REV pad {pin}"
            pins[pin] = name
    assert pins == EXPECTED, f"D_REV must have 1/K=VIN_PROT, 2/A=VIN_RAW; got {pins}"


@pytest.mark.parametrize("source", ["committed", "generated"])
def test_drev_anode_at_raw_cathode_at_protected(source, tmp_path):
    if source == "committed":
        text = (BASE / "base_station_v2.net").read_text()
    else:
        generator = tmp_path / "gen_base_station_netlist_v2.py"
        shutil.copyfile(BASE / generator.name, generator)
        result = subprocess.run([sys.executable, str(generator)], capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        text = (tmp_path / "base_station_v2.net").read_text()
    check_drev(text)


@pytest.mark.parametrize("fault", ["reversed", "missing", "wrong_part", "wrong_footprint", "duplicate"])
def test_gate_rejects_single_fault(fault):
    text = (BASE / "base_station_v2.net").read_text()
    check_drev(text)
    if fault == "reversed":
        text = text.replace('(ref "D_REV") (pin "1")', '(ref "D_REV") (pin "X")')
        text = text.replace('(ref "D_REV") (pin "2")', '(ref "D_REV") (pin "1")')
        text = text.replace('(ref "D_REV") (pin "X")', '(ref "D_REV") (pin "2")')
    elif fault == "missing":
        text = text.replace('(node (ref "D_REV") (pin "1"))', '')
    elif fault == "wrong_part":
        text = text.replace('SS34 reverse protection', 'unknown diode')
    elif fault == "wrong_footprint":
        text = text.replace('Diode_SMD:D_SMA', 'Diode_SMD:D_SMB')
    else:
        node = '(node (ref "D_REV") (pin "1"))'
        text = text.replace(node, node + '\n      ' + node)
    with pytest.raises(AssertionError):
        check_drev(text)
