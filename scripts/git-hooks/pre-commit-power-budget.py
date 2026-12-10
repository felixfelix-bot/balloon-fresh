#!/usr/bin/env python3
"""Validate the INDEX budget, never an unstaged repair. No readiness verdict."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

INPUTS = ('scripts/base_station_power_budget.py',
          'docs/analysis/base-station-power-budget/budget.json',
          'tests/test_base_station_power_budget.py')
TRIGGERS = set(INPUTS) | {'scripts/git-hooks/pre-commit-power-budget.py',
                         'tests/test_power_budget_active_commit.py',
                         '.githooks/pre-commit', '.github/workflows/test.yml'}


def main():
    changed = set(subprocess.check_output(['git', 'diff', '--cached', '--name-only',
                                          '--no-renames', '-z']).decode().split('\0'))
    if not changed & TRIGGERS:
        return 0
    if not os.environ.get('TMPDIR'):
        raise RuntimeError('TMPDIR required for staged budget snapshot')
    with tempfile.TemporaryDirectory(prefix='power-budget-index-', dir=os.environ['TMPDIR']) as td:
        subprocess.run(['git', 'checkout-index', f'--prefix={td}/', '--', *INPUTS], check=True)
        env = dict(os.environ, PYTHONPATH='', PYTEST_ADDOPTS='', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
        for command in ([sys.executable, '-B', 'scripts/base_station_power_budget.py', '--check'],
                        [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests',
                         '-p', 'test_base_station_power_budget.py', '-v']):
            subprocess.run(command, cwd=Path(td), env=env, check=True)
    print('power-budget-hook: PASS staged bookkeeping; regulator approval remains BLOCKED')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f'power-budget-hook: REFUSED — {exc}', file=sys.stderr)
        sys.exit(1)
