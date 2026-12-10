#!/usr/bin/env python3
"""Enforce the indexed readiness declaration and artifact, never working copies."""
from pathlib import Path
import subprocess
import sys
import tempfile

INPUTS = ("docs/prestretch/actuation-status.json",
          "tracker/hardware/pressure-controller-core/core.xml",
          "scripts/check_prestretch_readiness.py",
          "scripts/check_prestretch_actuator_presence.py")
TRIGGERS = set(INPUTS) | {".githooks/pre-commit", "scripts/git-hooks/pre-commit-prestretch.py",
                         "tests/test_prestretch_readiness.py",
                         "tests/test_prestretch_actuator_presence.py"}


def main():
    changed = subprocess.check_output([
        "git", "diff", "--cached", "--name-only", "--no-renames", "-z"
    ]).decode().split("\0")
    if not any(name in TRIGGERS or name.startswith(("docs/prestretch/",
               "tracker/hardware/pressure-controller-core/")) for name in changed):
        return 0
    with tempfile.TemporaryDirectory(prefix="prestretch-index-") as td:
        snapshot = Path(td)
        subprocess.run(["git", "checkout-index", f"--prefix={snapshot}/", "--", *INPUTS], check=True)
        subprocess.run([sys.executable, str(snapshot / "scripts/check_prestretch_readiness.py"),
                        "--root", td], cwd=td, check=True)
    print("prestretch-hook: PASS -- indexed declaration only; NOT safe to arm")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"prestretch-hook: REFUSED -- {exc}", file=sys.stderr)
        sys.exit(1)
