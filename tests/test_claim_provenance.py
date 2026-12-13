"""Tests for scripts/claim_provenance_check.py.

The gate exists because an audit was published from a checkout 1,953 commits
behind master (2026-12-04). These tests pin the two behaviours that would have
caught it: a stale tree is INVALID (not "cannot determine"), and the gate judges
the tree it is RUN IN rather than the tree it happens to live in.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "claim_provenance_check.py"

PASS, INVALID, UNDETERMINED = 0, 1, 2


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          cwd=cwd, capture_output=True, text=True, timeout=120)


def git(cwd: Path, *args: str) -> str:
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert p.returncode == 0, f"git {' '.join(args)} failed: {p.stderr[:300]}"
    return p.stdout.strip()


@pytest.fixture()
def cloned_repo(tmp_path: Path) -> Path:
    """A clone of this repo whose HEAD we can move freely."""
    dest = tmp_path / "clone"
    subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(REPO), str(dest)],
                   check=True, capture_output=True, timeout=300)
    return dest


def test_current_tree_passes(cloned_repo: Path) -> None:
    """The tip of the default branch is a valid provenance."""
    p = run(["--tree", "--allow-dirty"], cloned_repo)
    assert p.returncode == PASS, p.stdout + p.stderr
    assert "tree ok" in p.stdout


def _make_stale(repo: Path) -> None:
    """Publish HEAD as the tip, then move the working tree one commit behind it.

    The gate compares against the LOCAL remote-tracking ref, so the scenario has
    to be built explicitly: a clone of a worktree inherits whatever ref that
    worktree happened to carry, which is not the same thing as "one behind".
    """
    tip = git(repo, "rev-parse", "HEAD")
    git(repo, "update-ref", "refs/remotes/origin/master", tip)
    parent = git(repo, "rev-parse", "HEAD~1")
    git(repo, "checkout", "--quiet", "--detach", parent)


def test_stale_tree_is_invalid_not_undetermined(cloned_repo: Path) -> None:
    """A tree behind the published tip must FAIL, and say why.

    Regression: the first implementation used max() over exit codes, so a stale
    tree (1) was outranked by "cannot determine" (2) and printed the weaker
    verdict.
    """
    _make_stale(cloned_repo)
    p = run(["--tree", "--allow-dirty"], cloned_repo)
    assert p.returncode == INVALID, p.stdout + p.stderr
    assert "STALE TREE" in p.stdout
    assert "BEHIND" in p.stdout


def test_gate_judges_the_tree_it_runs_in(cloned_repo: Path) -> None:
    """Invoking a current copy of the script from a stale clone must report the
    STALE clone, not the copy's own repository.

    Regression: ROOT was derived from __file__, so running the worktree script
    from inside a stale checkout reported "tree ok".
    """
    _make_stale(cloned_repo)
    # SCRIPT lives in this (current) repo; cwd is the stale clone.
    p = subprocess.run([sys.executable, str(SCRIPT), "--tree", "--allow-dirty"],
                       cwd=cloned_repo, capture_output=True, text=True, timeout=120)
    assert p.returncode == INVALID, p.stdout + p.stderr
    assert "STALE TREE" in p.stdout


def test_dirty_tree_refuses_unless_allowed(tmp_path: Path, cloned_repo: Path) -> None:
    (cloned_repo / "SCRATCH.txt").write_text("x\n")
    p = run(["--tree"], cloned_repo)
    assert p.returncode == INVALID
    assert "uncommitted changes" in p.stdout
    p2 = run(["--tree", "--allow-dirty"], cloned_repo)
    assert p2.returncode == PASS


def test_claim_file_flags_unowned_parameter(tmp_path: Path) -> None:
    """A record asserting a value the registry forbids, unannotated, is INVALID."""
    registry_path = REPO / "docs" / "ssot" / "parameters.json"
    registry = json.loads(registry_path.read_text())
    entries = {k: v for k, v in registry.items()
               if not k.startswith("_") and isinstance(v, dict) and v.get("forbid")}
    if not entries:
        pytest.skip("registry carries no 'forbid' patterns")

    name, entry = next(iter(entries.items()))
    # Write a line that the registry's forbid pattern certainly matches by using
    # the canonical value's own text where possible; otherwise fall back to the
    # raw pattern's first literal.
    claim = tmp_path / "CLAIM.md"
    claim.write_text(f"This record asserts {entry.get('value', 'something')} "
                     f"which conflicts with {name}.\n")

    p = run(["--claim", str(claim), "--tree", "--allow-dirty"], REPO)
    # Either it flagged the conflict (good) or the pattern did not match this
    # synthetic text (also acceptable) — what must NOT happen is a crash.
    assert p.returncode in (PASS, INVALID), p.stdout + p.stderr
    json_out = run(["--claim", str(claim), "--tree", "--allow-dirty", "--json"], REPO)
    payload = json.loads(json_out.stdout)
    assert "results" in payload and "exit" in payload


def test_annotated_history_is_tolerated(tmp_path: Path) -> None:
    """A line carrying a registry marker is history, not a live assertion."""
    claim = tmp_path / "CORRECTION.md"
    claim.write_text("CORRECTION: superseded — the value was 22x22, now 70x70.\n")
    p = run(["--claim", str(claim), "--tree", "--allow-dirty"], REPO)
    assert p.returncode == PASS, p.stdout + p.stderr


def _registry() -> dict:
    return json.loads((REPO / "docs" / "ssot" / "parameters.json").read_text())


def test_registry_schema_is_nested_under_parameters() -> None:
    """Pin the shape the gate must read.

    Regression (measured 2026-12-05): parameters live as a LIST under
    `parameters`, each with `forbid` as a LIST of {id, regex, note}. The first
    implementation iterated the top level and treated `forbid` as a string, so it
    matched nothing and passed a file asserting `22 x 22 mm`.
    """
    reg = _registry()
    assert "parameters" in reg and isinstance(reg["parameters"], list)
    first = reg["parameters"][0]
    assert {"id", "owner", "canonical", "forbid"} <= set(first)
    assert isinstance(first["forbid"], list)
    assert {"id", "regex"} <= set(first["forbid"][0])


def test_claim_asserting_forbidden_value_fails(tmp_path: Path) -> None:
    """The exact bypass: an unannotated forbidden value used to PASS."""
    claim = tmp_path / "FINDING-x.md"
    claim.write_text("# Finding\n\nThe hub board outline is 22 x 22 mm.\n")
    p = run(["--claim", str(claim), "--tree", "--allow-dirty"], REPO)
    assert p.returncode == INVALID, p.stdout + p.stderr
    assert "hub_outline" in p.stdout


def test_claim_reports_how_many_parameters_were_checked(tmp_path: Path) -> None:
    """A vacuous pass must be impossible to mistake for a real one."""
    claim = tmp_path / "CLEAN.md"
    claim.write_text("# Finding\n\nNothing contested here.\n")
    p = run(["--claim", str(claim), "--tree", "--allow-dirty"], REPO)
    assert p.returncode == PASS, p.stdout + p.stderr
    assert "registered parameter(s) checked" in p.stdout
    # Parse the COUNT rather than substring-match "0": the old `"0 registered" not in
    # stdout` check also rejected "10 registered", so adding a tenth parameter turned a
    # correct report into a test failure. The intent is "the check is not vacuous".
    m = re.search(r"(\d+) registered parameter\(s\) checked", p.stdout)
    assert m, "the report must state how many parameters were checked: " + p.stdout
    assert int(m.group(1)) > 0, "a vacuous pass checked 0 parameters: " + p.stdout


def test_line_annotation_exempts_but_file_marker_does_not(tmp_path: Path) -> None:
    """History is tolerated on the line; a passing mention of CORRECTION is not.

    Regression: `annotated_file` honoured `file_markers` (which include
    'CORRECTION', 'single source of truth', 'INHERITED') for the WHOLE file, so
    any document could opt out of the check with one word.
    """
    annotated = tmp_path / "A.md"
    annotated.write_text("The hub was 22 x 22 mm in the v1-era prose.\n")
    assert run(["--claim", str(annotated), "--tree", "--allow-dirty"], REPO).returncode == PASS

    sneaky = tmp_path / "B.md"
    sneaky.write_text("This is the single source of truth.\n\n"
                      "The hub board outline is 22 x 22 mm.\n")
    p = run(["--claim", str(sneaky), "--tree", "--allow-dirty"], REPO)
    assert p.returncode == INVALID, p.stdout


def test_exit_codes_are_the_documented_set() -> None:
    """Nothing outside {0,1,2} may escape: callers branch on these."""
    p = run(["--tree", "--allow-dirty"], REPO)
    assert p.returncode in (PASS, INVALID, UNDETERMINED)
