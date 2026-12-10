#!/usr/bin/env python3
"""Check staged v2 source/netlist, not the worktree. No PCB/readiness verdict."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HW = "tracker/hardware/base_station/"
PINMAP = HW + "test_regulator_pinmap_v2.py"
CONTRACT = "tests/test_netlist_v2_contract.py"
DIODE = "tests/test_base_station_v2_drev.py"
INPUTS = (HW + "gen_base_station_netlist_v2.py", HW + "base_station_v2.net",
          PINMAP, CONTRACT, DIODE)
TRIGGERS = set(INPUTS) | {"scripts/git-hooks/pre-commit-regulator.py",
                          "tests/test_regulator_active_commit.py"}


def main():
    changed = set(subprocess.check_output([
        "git", "diff", "--cached", "--name-only", "--no-renames", "-z"
    ]).decode().split("\0"))
    if not changed & TRIGGERS:
        return 0
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise RuntimeError("TMPDIR is required for the staged regulator snapshot")
    with tempfile.TemporaryDirectory(prefix="regulator-index-", dir=tmpdir) as td:
        snapshot = Path(td)
        # checkout-index refuses missing index entries, even if the worktree has them.
        subprocess.run(["git", "checkout-index", f"--prefix={snapshot}/", "--", *INPUTS],
                       check=True)
        env = dict(os.environ, TMPDIR=td, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
        env.pop("PYTHONPATH", None)
        env.pop("PYTEST_ADDOPTS", None)
        # All suites preserve the indexed netlist and generate only isolated output.
        for suite, count in ((PINMAP, 6), (CONTRACT, 20), (DIODE, 7)):
            report = snapshot / "result.xml"
            subprocess.run([sys.executable, "-m", "pytest", suite, "-q", "--tb=short",
                            "--junitxml=" + str(report)], cwd=snapshot, env=env, check=True)
            result = ET.parse(report)
            if len(result.findall(".//testcase")) != count or result.findall(".//skipped"):
                raise RuntimeError(f"missing/skipped regulator controls: {suite}")
    print("regulator-hook: PASS -- staged source/netlist only; no PCB verdict", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError, ET.ParseError) as exc:
        print(f"regulator-hook: REFUSED -- {exc}", file=sys.stderr)
        sys.exit(1)
