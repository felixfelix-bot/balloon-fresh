#!/usr/bin/env python3
"""Judge the INDEXED v2 netlist with tracker/hardware/netlist_pad_map.py; never the worktree.

The gate resolves every connected pad against the footprint the netlist names, using the
project's fp-lib-table and a module beside the netlist. A candidate commit therefore has
to be judged on the STAGED bytes of the netlist, the gate, and that support tree:
a working-tree edit that repairs an indexed defect must not rescue the commit, and a
working-tree edit that breaks a good index must not refuse it.

Exit 0 = the indexed netlist passes. Exit 1 = REFUSED: a measured defect, the gate could
not run, or the gate is not in the index. There is no override switch and no skip path --
a missing validator means no verdict, and no verdict is not a pass.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

NET = "tracker/hardware/base_station/base_station_v2.net"
PROJECT = "tracker/hardware/base_station"
GATE = "tracker/hardware/netlist_pad_map.py"
REFS = "U_MCU,U_LR1,U_LR2"
TRIGGERS = {
    GATE,
    NET,
    PROJECT + "/gen_base_station_netlist_v2.py",
    PROJECT + "/gen_base_station_schematic.py",
    PROJECT + "/fp-lib-table",
    "scripts/git-hooks/pre-commit-netlist-pad-map.py",
    "tests/test_netlist_pad_map_active_commit.py",
}


def staged(path_spec):
    """Indexed paths under `path_spec`: a directory is not itself an index entry."""
    out = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--", path_spec])
    return [p for p in out.decode().split("\0") if p]


def main():
    changed = set(subprocess.check_output(
        ["git", "diff", "--cached", "--name-only", "--no-renames", "-z"]).decode().split("\0"))
    if not changed & TRIGGERS:
        return 0
    if not staged(GATE):
        # NOT a graceful degradation. A gate that quietly stands down for its own
        # absence is a one-file bypass: delete the validator, commit lands. Refuse.
        raise RuntimeError(f"{GATE} is not in the index; there is no pad-map verdict "
                           "for this commit, so it cannot be accepted")
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise RuntimeError("TMPDIR is required for the staged netlist snapshot")
    with tempfile.TemporaryDirectory(prefix="netlist-pad-map-index-", dir=tmpdir) as td:
        snapshot = Path(td)
        # checkout-index needs real entries; the project directory is staged file by file.
        subprocess.run(["git", "checkout-index", f"--prefix={snapshot}/", "--",
                        GATE, *staged(PROJECT)], check=True)
        env = dict(os.environ, TMPDIR=td)
        env.pop("PYTHONPATH", None)
        result = subprocess.run([sys.executable, GATE, "--netlist", NET, "--require-refs", REFS],
                                cwd=snapshot, env=env, text=True, capture_output=True)
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        if result.returncode != 0:
            raise RuntimeError("the pad-map gate judged the INDEXED netlist defective "
                               f"(gate exit {result.returncode}); see its output above")
    print("netlist-pad-map-hook: PASS -- indexed netlist only; no PCB verdict", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"netlist-pad-map-hook: REFUSED -- {exc}", file=sys.stderr)
        sys.exit(1)
