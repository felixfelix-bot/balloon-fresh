"""Real staged RED/GREEN controls in disposable repos, no shared-index mutation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = 'docs/analysis/base-station-power-budget/budget.json'
HOOK = 'scripts/git-hooks/pre-commit-power-budget.py'
FILES = [DATA, HOOK, 'scripts/base_station_power_budget.py', 'tests/test_base_station_power_budget.py']


class StagedTests(unittest.TestCase):
    def run_control(self, poison=None, repair=False):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as td:
            repo = Path(td)
            subprocess.run(['git', 'init', '-q', td], check=True)
            for f in FILES:
                (repo / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / f, repo / f)
            good = (repo / DATA).read_text()
            if poison:
                data = json.loads(good)
                poison(data)
                (repo / DATA).write_text(json.dumps(data))
            subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
            if repair:
                (repo / DATA).write_text(good)
            return subprocess.run([sys.executable, HOOK], cwd=repo, text=True,
                                  capture_output=True, env=dict(os.environ, TMPDIR=td))

    def test_green(self):
        r = self.run_control()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Ran 13 tests', r.stderr)

    def test_unknown_exclusion_staged_repair_cannot_hide(self):
        r = self.run_control(lambda d: d['unresolved'].pop('sx1280'), repair=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('mandatory unknown excluded', r.stdout)

    def test_wrong_supply_staged(self):
        r = self.run_control(lambda d: d['modules']['f33'].update(rail='3V3_RADIO'))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('wrong supply', r.stdout)

    def test_active_hook_wiring(self):
        hook = (ROOT / '.githooks/pre-commit').read_text()
        self.assertLess(hook.index('python3 "$ROOT/scripts/git-hooks/pre-commit-power-budget.py" || exit 1'),
                        hook.index('if [ "${SKIP_FAB_GUARD:-}"'))


if __name__ == '__main__':
    unittest.main()
