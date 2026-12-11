"""Independent NiceRF LoRa2021 V1.3 §7 p6 oracle, not generator constants.
Only source connectivity: not firmware IRQ configuration, RF or board readiness.
"""
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'tracker/hardware/base_station'


def radio_check(text):
    for i in (1, 2):
        ref = f'U_LR{i}'
        assert re.search(r'\(comp \(ref "' + ref + r'"\)\s*\(value "LoRa2021_Castellated - [^"]+"\)', text), 'wrong module identity'
        expected = {'1': '+3V3_LR', **{p: 'GND' for p in ('2','8','11','12','18')},
                    '3': f'SPI{i}_MISO', '4': f'SPI{i}_MOSI', '5': f'SPI{i}_SCK',
                    '6': f'LR{i}_CS_N', '7': f'LR{i}_BUSY', '14': f'LR{i}_RESET_N', '15': f'LR{i}_IRQ'}
        actual = {}
        for name, body in re.findall(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\n    \)', text, re.S):
            for pin in re.findall(r'\(node \(ref "' + ref + r'"\) \(pin "([^"]+)"\)\)', body):
                assert pin not in actual, 'duplicate node'
                actual[pin] = name
        assert actual == expected, f'{ref}: vendor oracle mismatch: {actual}'


@pytest.mark.parametrize('source', ['committed', 'generated'])
def test_radio_vendor_oracle(source, tmp_path):
    if source == 'generated':
        script = tmp_path / 'gen_base_station_netlist_v2.py'
        shutil.copyfile(BASE / script.name, script)
        subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
        text = (tmp_path / 'base_station_v2.net').read_text()
    else:
        text = (BASE / 'base_station_v2.net').read_text()
    radio_check(text)


@pytest.mark.parametrize('source', ['committed', 'generated'])
def test_no_phantom_ethernet_clock(source, tmp_path):
    """Pad 43 does not exist on the S3 module and no Ethernet hardware is chosen.

    RED before the fix: both the committed netlist and the generator emitted
    `("43", "ETH_REFCLK")` -- a single-node net on a pad the module does not have.
    """
    if source == 'generated':
        script = tmp_path / 'gen_base_station_netlist_v2.py'
        shutil.copyfile(BASE / script.name, script)
        subprocess.run([sys.executable, str(script)], check=True, capture_output=True)
        text = (tmp_path / 'base_station_v2.net').read_text()
    else:
        text = (BASE / 'base_station_v2.net').read_text()
    assert 'ETH_REFCLK' not in text
    assert '(node (ref "U_MCU") (pin "43"))' not in text


def _lib_table():
    text = (BASE / 'fp-lib-table').read_text()
    declared = {}
    for name, uri in re.findall(r'\(lib \(name "([^"]+)"\)[^\n]*?\(uri "([^"]+)"\)', text):
        assert name not in declared, f'duplicate library nickname {name}'
        declared[name] = uri.replace('${KIPRJMOD}', str(BASE))
    return declared


def test_lora_nickname_declared_and_resolves_to_checked_in_footprint():
    """Defect C: the lib_id `LoRa2021:LoRa2021_Castellated` resolved nowhere.

    The nickname must be declared in this project's `fp-lib-table` and point at a
    footprint file that is actually in git. The repo already carries six copies of
    this land set; this asserts the one the netlist uses is the byte-identical,
    handover-documented hub copy, so a silent geometry edit is caught.
    """
    declared = _lib_table()
    assert 'LoRa2021' in declared, f'LoRa2021 nickname not declared: {sorted(declared)}'
    library = Path(declared['LoRa2021'])
    assert library.is_dir(), f'declared library path missing: {library}'
    item = library / 'LoRa2021_Castellated.kicad_mod'
    assert item.is_file(), f'declared footprint missing: {item}'
    pads = sorted(int(n) for n in re.findall(r'\(pad "(\d+)"', item.read_text()))
    assert pads == list(range(1, 19)), f'expected the 18-pad bare land set, got {pads}'
    reference = ROOT / 'tracker/hardware/hub_board_diy/custom.pretty/LoRa2021_Castellated.kicad_mod'
    assert hashlib.sha256(item.read_bytes()).hexdigest() == \
        hashlib.sha256(reference.read_bytes()).hexdigest(), \
        'vendored LoRa2021 footprint drifted from the hub board copy'


@pytest.mark.parametrize('fault', ['ground_miso', 'wrong_identity', 'missing', 'duplicate'])
def test_radio_oracle_rejects(fault):
    text = (BASE / 'base_station_v2.net').read_text()
    radio_check(text)
    if fault == 'ground_miso':
        text = text.replace('(ref "U_LR1") (pin "3")', '(ref "U_LR1") (pin "8")')
    elif fault == 'wrong_identity':
        text = text.replace('LoRa2021_Castellated -', 'LoRa2021F33 -')
    else:
        node = '(node (ref "U_LR1") (pin "3"))'
        text = text.replace(node, '' if fault == 'missing' else node + node)
    with pytest.raises(AssertionError):
        radio_check(text)
