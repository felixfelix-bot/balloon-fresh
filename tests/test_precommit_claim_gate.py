"""The staged-report claim gate must not refuse every docs/analysis commit.

Regression (measured 2026-12-10): `.githooks/pre-commit` ran the tree check with
`--allow-dirty` and then, for each staged report, ran the *claim* check WITHOUT
it. A staged report is uncommitted by definition, so `check_tree` reported
"working tree has uncommitted changes" and the hook refused the commit. Any
report that asserted no unowned parameter was impossible to commit: the file was
found clean, and the commit was still blocked.

The fix must not weaken the gate. Two behaviours are pinned here:

1. A clean report may be committed from a tree at the published tip.
2. A report written from a tree BEHIND the published tip is still refused.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def git(cwd: Path, *args: str) -> str:
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert p.returncode == 0, f"git {' '.join(args)} failed: {p.stderr[:400]}"
    return p.stdout.strip()


@pytest.fixture()
def clone(tmp_path: Path) -> Path:
    dest = tmp_path / "clone"
    subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(REPO), str(dest)],
                   check=True, capture_output=True, timeout=300)
    # A clone does not inherit the repo-local hooksPath, and the hook only runs
    # from .githooks — the same path core.hooksPath points at in the real repo.
    git(dest, "config", "core.hooksPath", ".githooks")
    # Test the hook under test, not the one last committed: a clone carries the
    # committed version, which would make these tests green against a fixed hook
    # and red for the wrong reason against an unfixed one.
    src = REPO / ".githooks" / "pre-commit"
    (dest / ".githooks" / "pre-commit").write_bytes(src.read_bytes())
    # The current hook needs its current dispatchers, including newly added ones.
    for gate in (REPO / "scripts" / "git-hooks").glob("pre-commit-*.py"):
        (dest / "scripts" / "git-hooks" / gate.name).write_bytes(gate.read_bytes())
    git(dest, "config", "user.email", "hook-test@localhost")
    git(dest, "config", "user.name", "hook test")
    git(dest, "update-ref", "refs/remotes/origin/master", git(dest, "rev-parse", "HEAD"))
    return dest


def stage_report(repo: Path, name: str = "PROBE.md", body: str = "Nothing contested here.\n") -> None:
    d = repo / "docs" / "analysis"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(f"# Probe\n\n{body}")
    git(repo, "add", str((d / name).relative_to(repo)))


def commit(repo: Path) -> subprocess.CompletedProcess:
    env = {"SKIP_FAB_GUARD": "1", "PATH": "/usr/local/bin:/usr/bin:/bin"}
    return subprocess.run(["git", "commit", "-m", "docs: probe report"], cwd=repo,
                          capture_output=True, text=True, timeout=300, env=env)


def test_clean_report_commits_at_published_tip(clone: Path) -> None:
    stage_report(clone)
    p = commit(clone)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "claim-provenance: PASS" in p.stdout + p.stderr


def test_report_from_stale_tree_is_still_refused(clone: Path) -> None:
    """The dirty-tree relaxation must not become a staleness bypass."""
    git(clone, "checkout", "--quiet", "--detach", git(clone, "rev-parse", "HEAD~1"))
    git(clone, "update-ref", "refs/remotes/origin/master", git(clone, "rev-parse", "HEAD@{1}"))
    stage_report(clone, "STALE.md")
    p = commit(clone)
    assert p.returncode != 0, "a report written from a stale tree must not commit"
    assert "claim-provenance" in (p.stdout + p.stderr)
