"""Exercise the shipped commit entrypoint with indexed, not worktree, netlists.

The gate these tests drive (tracker/hardware/netlist_pad_map.py) is owned by another
change. It is never stubbed: a stub would prove this wiring against a fake verdict.
Tests that need a verdict compare the commit outcome with the gate itself, so they
hold whichever verdict the netlist earns -- and fail if the entrypoint disagrees.
While the gate is absent the wiring is fail-closed, and
test_gate_missing_from_the_tree_fails_closed proves it refuses rather than passing.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
NET = "tracker/hardware/base_station/base_station_v2.net"
GATE = "tracker/hardware/netlist_pad_map.py"
HOOK = ".githooks/pre-commit"
WORKFLOW = ".github/workflows/test.yml"


REFS = "U_MCU,U_LR1,U_LR2"


def require_gate():
    # Not a skip: a skipped control is indistinguishable from a passing one in a
    # summary line. Until the gate lands this suite is RED, which is the honest state.
    if not (ROOT / GATE).exists():
        pytest.fail(f"RED: {GATE} does not exist yet; the hook has nothing real to run")


def gate_verdict():
    """The gate's own verdict on the COMMITTED netlist: (passes, output)."""
    result = subprocess.run(["python3", GATE, "--netlist", NET, "--require-refs", REFS],
                            cwd=ROOT, text=True, capture_output=True)
    return result.returncode == 0, result.stdout + result.stderr


def fixture_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    env = dict(os.environ, TMPDIR=str(tmp_path))
    # No SKIP_FAB_GUARD / FAB_GUARD_ACK anywhere: the new gate must not be reachable
    # through an override switch.
    for key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "SKIP_FAB_GUARD", "FAB_GUARD_ACK"):
        env.pop(key, None)

    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, env=env, text=True, capture_output=True)

    assert git("init").returncode == 0
    for key, value in (("user.name", "Test"), ("user.email", "test@example.invalid"),
                       ("commit.gpgsign", "false")):
        assert git("config", key, value).returncode == 0
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    # The gate resolves the project directory beside the netlist, so the fixture
    # carries tracker/hardware/base_station whole rather than a hand-picked list.
    shutil.copytree(ROOT / "tracker/hardware/base_station",
                    repo / "tracker/hardware/base_station")
    for name in ("tests/test_netlist_v2_contract.py", "tests/test_base_station_v2_drev.py"):
        dst = repo / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dst)
    if (ROOT / GATE).exists():
        shutil.copy2(ROOT / GATE, repo / GATE)
    assert git("add", ".").returncode == 0
    # Fixture history is created with hooks explicitly disabled. Every candidate commit
    # below runs the real hook: no --no-verify, no hooksPath override, no skip switch.
    boot = git("-c", "core.hooksPath=/dev/null", "commit", "-m", "fixture")
    assert boot.returncode == 0, boot.stdout + boot.stderr
    (repo / ".githooks").mkdir()
    shutil.copy2(ROOT / HOOK, repo / ".githooks/pre-commit")
    assert git("config", "core.hooksPath", ".githooks").returncode == 0
    return repo, git


def test_real_staged_v2_netlist_verdict_agrees_with_the_gate(tmp_path):
    """The REAL committed netlist, staged byte-for-byte, gets the gate's own verdict.

    No synthetic defect: this stages the actual base_station_v2.net and requires the
    commit entrypoint to agree with running the gate directly. A defective netlist
    must be REFUSED by the commit; a clean one must commit. That is the property the
    wiring exists for, and it is checked on the real artefact rather than a sample.
    """
    require_gate()
    gate_ok, gate_output = gate_verdict()
    repo, git = fixture_repo(tmp_path)
    path = repo / NET
    good = path.read_text()
    path.write_text(good + "\n")  # whitespace only: indexed bytes are the real netlist
    assert git("add", NET).returncode == 0
    path.write_text(good)
    before = git("rev-parse", "HEAD").stdout
    result = git("commit", "-m", "stage the real v2 netlist")
    output = result.stdout + result.stderr
    assert (result.returncode == 0) == gate_ok, output + "\n--- gate ---\n" + gate_output
    if gate_ok:
        assert "netlist-pad-map-hook: PASS" in output, output
        assert git("rev-parse", "HEAD").stdout != before
    else:
        assert "netlist-pad-map-hook: REFUSED" in output, output
        assert git("rev-parse", "HEAD").stdout == before


@pytest.mark.parametrize("ref", ["U_MCU", "U_LR1", "U_LR2"])
def test_staged_bad_pad_worktree_good_refused(tmp_path, ref):
    """A defective pad number in the INDEX is refused even with a clean worktree."""
    require_gate()
    repo, git = fixture_repo(tmp_path)
    path = repo / NET
    good = path.read_text()
    # U_MCU pad 13 is a real net member; moving it to 999 leaves a pad the part does
    # not have -- a defect no regulator or diode check interrogates.
    pin = '13' if ref == "U_MCU" else '[^"]+'
    bad, count = re.subn(r'(\(node \(ref "' + ref + r'"\) \(pin ")' + pin + r'"',
                         r'\g<1>999"', good, count=1)
    assert count == 1, f"fixture netlist has no {ref} node to defect"
    path.write_text(bad)
    assert git("add", NET).returncode == 0
    path.write_text(good)
    before = git("rev-parse", "HEAD").stdout
    result = git("commit", "-m", "defective indexed pad")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "netlist-pad-map-hook: REFUSED" in output, output
    assert git("rev-parse", "HEAD").stdout == before


def test_index_decides_not_the_worktree(tmp_path):
    """The commit is judged on the INDEX bytes; the worktree copy is irrelevant.

    Deliberately verdict-agnostic: this proves the index/worktree separation, not that
    the committed netlist is clean (that is the gate's own finding, recorded in
    docs/analysis/base-v2-pinmap-fix/baseline.md). Whichever verdict the real gate
    returns, the commit must return the SAME verdict while the worktree says the
    opposite.
    """
    require_gate()
    gate_ok, gate_output = gate_verdict()
    repo, git = fixture_repo(tmp_path)
    path = repo / NET
    path.write_text(path.read_text() + "\n")   # staged: the real netlist
    assert git("add", NET).returncode == 0
    before = git("rev-parse", "HEAD").stdout
    # Worktree now contradicts the index. If the hook read the worktree it would flip.
    path.write_text("this worktree copy is not a netlist\n")
    result = git("commit", "-m", "index bytes only")
    output = result.stdout + result.stderr
    assert (result.returncode == 0) == gate_ok, output + "\n--- gate ---\n" + gate_output
    if gate_ok:
        assert "netlist-pad-map-hook: PASS" in output, output
        assert git("rev-parse", "HEAD").stdout != before
        # The pre-existing regulator gate must still run in the same commit.
        assert "regulator-hook: PASS" in output, output
    else:
        assert "netlist-pad-map-hook: REFUSED" in output, output
        assert git("rev-parse", "HEAD").stdout == before


def test_gate_missing_from_the_tree_fails_closed(tmp_path):
    """No gate in the tree means no verdict: refuse, never pass.

    This closes the one-file bypass: delete the validator and the commit lands. It is
    also the honest state before the gate lands in a separate change -- and the reason
    this suite cannot go green until the real gate exists.
    """
    repo, git = fixture_repo(tmp_path)
    if (repo / GATE).exists():
        assert git("rm", "--cached", GATE).returncode == 0
        (repo / GATE).unlink()
    path = repo / NET
    path.write_text(path.read_text() + "\n")
    assert git("add", NET).returncode == 0
    result = git("commit", "-m", "netlist change without a pad-map validator")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "netlist-pad-map-hook: REFUSED" in output, output
    assert GATE in output, output
    assert "PASS" not in output.split("netlist-pad-map-hook")[1][:200], output


# Gates that already exist and MUST keep running: this change adds one, it does not
# trade one for another.
EXISTING_GATES = (
    "scripts/git-hooks/pre-commit-rf.py",
    "scripts/git-hooks/pre-commit-regulator.py",
    "scripts/git-hooks/pre-commit-power-budget.py",
    "scripts/git-hooks/pre-commit-prestretch.py",
    "scripts/git-hooks/pre-commit-regulator-boards.py",
)
NEW_HOOK = "scripts/git-hooks/pre-commit-netlist-pad-map.py"


def test_hook_keeps_existing_gates_and_runs_new_one_before_the_override():
    hook = (ROOT / HOOK).read_text()
    for gate in EXISTING_GATES:
        assert gate in hook, f"hook lost the existing gate {gate}"
    assert NEW_HOOK in hook, "hook does not invoke the netlist pad-map hook"
    override = 'if [ "${SKIP_FAB_GUARD:-}" = "1" ]'
    assert override in hook, "fixture for the fab-guard override moved; update this test"
    assert hook.index(NEW_HOOK) < hook.index(override), (
        "the netlist pad-map gate must run before SKIP_FAB_GUARD can exit 0")


def test_ci_runs_the_gate_and_its_commit_controls():
    workflow = (ROOT / WORKFLOW).read_text()
    assert "tracker/hardware/netlist_pad_map.py" in workflow, (
        "CI never invokes the netlist pad-map gate")
    assert "tests/test_netlist_pad_map_active_commit.py" in workflow, (
        "CI never proves the commit entrypoint refuses")
    for step in ("tests/test_regulator_active_commit.py",
                 "tests/test_power_budget_active_commit.py"):
        assert step in workflow, f"CI lost the existing step {step}"
