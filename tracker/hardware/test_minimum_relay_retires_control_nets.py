"""Dropping a radio must retire its control nets, not leave them hanging off the MCU.

Measured 2026-12-13 on `minimum-relay/v11_minimum_relay.net` (99 components, 333
connected nodes). The variant removes `U_C` and `U_LORA1280`; `v11_emit()` filters the
removed refs out of every net and then drops nets that became EMPTY:

    removed = {c[0] for c in v11_components()} - {c[0] for c in comps}
    nets = [(n, [(r, p) for r, p in nodes if r not in removed], src) ...]
    nets = [n for n in nets if n[1]]

That is correct for a net whose ONLY node was on the removed part. It is wrong for a net
that also carried an MCU pin: filtering leaves `[(U1, pin)]`, the net is non-empty, so it
survives as a one-node control net hanging off the microcontroller with nothing on the
other end.

Six such nets exist in the emitted variant, all from the E28 site being absent from the
component set while its control nets remain in the registry:

    /E28_CS_N     U1.10
    /E28_BUSY     U1.31
    /E28_RESET_N  U1.32
    /E28_DIO1     U1.33
    /E28_DIO2     U1.11
    /E28_DIO3     U1.34

Three of those (`DIO1/2/3`) were invisible until the numbered-suffix fix landed, which is
how the count went 11 -> 14 and why this test asserts all six by name.

The honest repair is to move a net that no longer reaches any populated part onto the
netless list — the pin is genuinely unassigned in THIS variant — rather than delete the
net silently or leave it dangling. Deleting it would lose the information that the pin
was once assigned; leaving it dangling fails the endpoint gate, correctly.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCH_DIR = REPO / "tracker" / "hardware" / "schematics" / "flight_board"
VARIANT_DIR = SCH_DIR / "minimum-relay"
NETLIST = VARIANT_DIR / "v11_minimum_relay.net"
GATE = REPO / "tracker" / "hardware" / "netlist_pad_map.py"

E28_CONTROLS = {
    '/E28_CS_N': ('U1', '10'),
    '/E28_BUSY': ('U1', '31'),
    '/E28_RESET_N': ('U1', '32'),
    '/E28_DIO1': ('U1', '33'),
    '/E28_DIO2': ('U1', '11'),
    '/E28_DIO3': ('U1', '34'),
}


def parse_nets(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    nets = {}
    for code, name, body in re.findall(
            r'\(net \(code "?(\d+)"?\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)',
            text, re.S):
        nets[name] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', body)
    return nets


@pytest.fixture(scope="module")
def nets():
    if not NETLIST.exists():
        pytest.fail(
            f"{NETLIST} is missing. Regenerate it:\n"
            "  /usr/bin/python3 tracker/hardware/schematics/flight_board/build_v11_sch.py"
        )
    return parse_nets(NETLIST)


def test_no_e28_control_net_survives_with_a_single_mcu_node(nets):
    """The six nets that were left hanging when the E28 site was removed."""
    offenders = {
        name: nodes for name, nodes in nets.items()
        if name in E28_CONTROLS and nodes == [E28_CONTROLS[name]]
    }
    assert not offenders, (
        "these control nets still dangle off the MCU with no populated peer: "
        f"{sorted(offenders)}; they must be retired to the netless list, not emitted"
    )


def test_removed_sites_leave_no_net_reaching_only_the_mcu(nets):
    """The generalisation, so a future variant removal cannot reintroduce this."""
    orphans = []
    for name, nodes in nets.items():
        if len(nodes) != 1:
            continue
        ref, pin = nodes[0]
        if ref != 'U1':
            continue
        segments = {s for s in re.split(r'[^A-Z0-9]+', name.upper()) if s}
        if any(s.rstrip('0123456789') in
               {'CS', 'NSS', 'RESET', 'RST', 'BUSY', 'IRQ', 'DIO', 'CE', 'EN', 'INT', 'SYNC'}
               for s in segments):
            orphans.append((name, nodes[0]))
    assert not orphans, f"single-node control nets left on the MCU: {sorted(orphans)}"


def test_the_variant_still_carries_its_retained_radios(nets):
    """The fix must not be achieved by deleting real wiring."""
    u3 = [n for n, nodes in nets.items() if ('U3', '6') in nodes]
    u2 = [n for n, nodes in nets.items() if ('U2', '1') in nodes]
    assert u3, "U3 chip-select must still be a real net"
    assert u2, "U2 must still be powered"


def test_the_gate_passes_the_variant_once_the_orphans_are_retired():
    """Run the real gate. It is the authority, not this file's reimplementation."""
    result = subprocess.run(
        [sys.executable, str(GATE), '--netlist', str(NETLIST),
         '--require-refs', 'U1,U2,U3'],
        capture_output=True, text=True, cwd=str(REPO),
    )
    output = result.stdout + result.stderr
    assert 'no MCU endpoint' not in output, output
