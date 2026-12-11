#!/usr/bin/env python3
"""Check staged netlist and staged footprint inputs, never an unstaged repair.

Resolution/existence only: not datasheet function, ERC, DRC or order readiness.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def main():
    try:
        names = subprocess.run(['git', 'diff', '--cached', '--name-only', '-z'],
                               check=True, capture_output=True).stdout.decode().split('\0')
        triggers = ('tracker/hardware/base_station/', 'tracker/hardware/netlist_pad_map.py',
                    'tests/test_netlist_pad_map.py', 'scripts/git-hooks/pre-commit-netlist-pads.py',
                    'scripts/git-hooks/pre-commit-board-gates.py', '.github/workflows/ci-host-tests.yml')
        if not any(n.startswith(triggers) for n in names):
            return 0
        files = subprocess.run(['git', 'ls-files', '-z'], check=True,
                               capture_output=True).stdout.decode().split('\0')
        with tempfile.TemporaryDirectory(prefix='netlist-pad-index-', dir=os.environ.get('TMPDIR')) as td:
            root = Path(td)
            # Include only the gate's inputs and parser, not unrelated board artifacts.
            for name in files:
                if not (name.startswith('tracker/hardware/base_station/') or
                        name == 'tracker/hardware/netlist_pad_map.py'):
                    continue
                blob = subprocess.run(['git', 'show', ':' + name], check=True, capture_output=True).stdout
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(blob)
            gate = root / 'tracker/hardware/netlist_pad_map.py'
            parser = root / 'tracker/hardware/base_station/gen_base_station_schematic.py'
            net = root / 'tracker/hardware/base_station/base_station_v2.net'
            if not all(p.is_file() for p in (gate, parser, net)):
                print('REFUSED: staged gate, parser or v2 netlist missing')
                return 2
            return subprocess.run([sys.executable, str(gate), '--netlist', str(net)]).returncode
    except (OSError, UnicodeError, subprocess.CalledProcessError) as exc:
        print(f'REFUSED: cannot measure staged netlist inputs: {exc}')
        return 2


if __name__ == '__main__':
    sys.exit(main())
