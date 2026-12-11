#!/usr/bin/env python3
"""U_REG pad-map audit over the STAGED boards, not the worktree.

WHY. `pre-commit-regulator.py` already checks the staged generator AST and netlist against TI
SLVSAM2E section 6. It cannot see a board. On 2026-12-10 two boards that carry U_REG value
"TPS62163DSGR" -- so they read as ADR-158-corrected -- still had the input on PGND (pad 1) and
ground on VIN (pad 2). A commit that staged a board with that map was accepted.

CONTRACT. Runs only when a board or the policy files are staged, so ordinary commits pay
nothing. Extracts the staged copies with `git checkout-index` (never the working tree: a
staged-bad/worktree-good commit must be refused), then runs the audit with `--no-ledger`.
The ledger is deliberately bypassed here. A known-defective board is a fixed historical fact;
a commit that stages a defect must not inherit the suppression meant for that fact.

REFUSES (exit 1) rather than passing when TMPDIR is unset, pcbnew is unavailable, or the
staged board cannot be read. A board check that silently does not run is the failure mode this
guard exists to prevent.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

AUDIT = "tracker/hardware/regulator_pad_map.py"
LEDGER = "tracker/hardware/regulator_pad_map_ledger.json"
CONTROLS = "tests/test_regulator_pad_map.py"
HOOK = "scripts/git-hooks/pre-commit-regulator-boards.py"
POLICY = {AUDIT, LEDGER, CONTROLS, HOOK, "scripts/git-hooks/pre-commit-regulator.py",
          ".githooks/pre-commit", ".github/workflows/ci-host-tests.yml",
          "docs/analysis/regulator-pad-map-audit.md"}
# A ledger change alone can widen suppression without touching a board, so it triggers too.

# Kept in step with BOARDS_OF_RECORD in the audit module; the controls test pins the two
# together, so a board added to one and not the other fails CI rather than silently escaping.
BOARDS_OF_RECORD = (
    "tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb",
    "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb",
    "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb",
)


def main() -> int:
    root = Path(subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"]).decode().rstrip("\n"))
    os.chdir(root)
    changed = {os.fsdecode(p) for p in subprocess.check_output(
        ["git", "diff", "--cached", "--name-only", "--no-renames", "-z"]).split(b"\0") if p}
    indexed = {os.fsdecode(p) for p in subprocess.check_output(
        ["git", "ls-files", "-z"]).split(b"\0") if p}

    boards = sorted(p for p in changed & indexed if p.endswith(".kicad_pcb"))
    policy_change = bool(changed & POLICY)
    if not boards and not policy_change:
        return 0

    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise RuntimeError("TMPDIR is required for the staged board snapshot")

    with tempfile.TemporaryDirectory(prefix="regulator-boards-", dir=tmpdir) as td:
        snapshot = Path(td) / "tree"
        snapshot.mkdir()
        # Only the staged audit module, so the check cannot be shadowed by an uncommitted
        # worktree edit to the checker itself.
        subprocess.run(["git", "checkout-index", f"--prefix={snapshot}/", "--", AUDIT],
                       check=True)
        # Two modes, chosen by what is staged, and they ask different questions:
        #
        #  * a BOARD is staged  -> audit it with --no-ledger. Any deviation is a refusal,
        #    because ledger suppression is a historical fact about a specific board, not
        #    something a new commit may inherit.
        #  * only POLICY changed -> audit the boards of record WITH the STAGED ledger, which
        #    must reproduce today's measurements exactly. A weakened EXPECTED table stops
        #    matching the ledger and fails; a widened ledger entry fails the same way.
        if boards:
            extract = [p for p in boards if p in indexed]
            # TWO passes, because one is not enough in either direction:
            #   --no-ledger  a staged defect is a refusal even if the historical board is
            #                ledgered, so suppression is never inherited.
            #   with ledger  a board that has been REPAIRED and staged compliant must fail on
            #                its now-STALE entry; without this pass the repair commits cleanly
            #                and leaves a suppression behind that only CI would ever notice.
            modes = [["--no-ledger"], []]
            subprocess.run(["git", "checkout-index", f"--prefix={snapshot}/",
                            "--", LEDGER, *extract], check=True)
        else:
            extract = [p for p in BOARDS_OF_RECORD if p in indexed]
            if not extract:
                # Not a pass: this branch means the repository lost its boards of record.
                raise RuntimeError("policy change but no board to audit -- refusing, not passing")
            modes = [[]]
            subprocess.run(["git", "checkout-index", f"--prefix={snapshot}/",
                            "--", LEDGER, *extract], check=True)
            print("regulator-boards: policy change with no staged board; auditing the "
                  "boards of record against the staged ledger", flush=True)
        env = dict(os.environ, TMPDIR=td)
        env.pop("PYTHONPATH", None)
        for mode in modes:
            r = subprocess.run([sys.executable, str(snapshot / AUDIT), *mode, *extract],
                               cwd=snapshot, env=env, capture_output=True, text=True)
            out = (r.stdout or "") + (r.stderr or "")
            if r.returncode == 2:
                print(out, file=sys.stderr)
                raise RuntimeError("staged board audit could not run -- refusing, not passing")
            if r.returncode != 0:
                print(out, file=sys.stderr)
                print("regulator-boards: REFUSED -- U_REG pad map does not match TI SLVSAM2E "
                      "section 6, or the ledger no longer describes the measured boards. "
                      "Boards are correctable; suppression is not inherited by this gate.",
                      file=sys.stderr)
                return 1
            print(out.rstrip())
    print("regulator-boards: PASS -- staged U_REG pad maps checked against TI section 6",
          flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"regulator-boards: REFUSED -- {exc}", file=sys.stderr)
        sys.exit(1)
