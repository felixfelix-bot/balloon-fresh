"""Real normal commits through the shipped hook; no ready hardware fixture."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATUS = "docs/prestretch/actuation-status.json"
NET = "tracker/hardware/pressure-controller-core/core.xml"
GATE = "scripts/check_prestretch_readiness.py"
CONTRACT = {"schema_version": 1, "actuation_status": "not_ready", "safe_to_arm": False}


def repo_fixture(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    env = dict(os.environ, TMPDIR=str(tmp_path), SKIP_FAB_GUARD="1")
    for key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
        env.pop(key, None)
    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, env=env, text=True, capture_output=True)
    assert git("init").returncode == 0
    for key, value in (("user.name", "Test"), ("user.email", "test@example.invalid"),
                       ("core.hooksPath", ".githooks"), ("commit.gpgsign", "false")):
        assert git("config", key, value).returncode == 0
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    for name in (".githooks/pre-commit", NET):
        dest = repo / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dest)
    (repo / STATUS).parent.mkdir(parents=True, exist_ok=True)
    (repo / STATUS).write_text(json.dumps(CONTRACT))
    assert git("add", ".").returncode == 0
    assert git("-c", "core.hooksPath=/dev/null", "commit", "-m", "bootstrap").returncode == 0
    return repo, git


def test_staged_ready_worktree_not_ready_refused(tmp_path):
    repo, git = repo_fixture(tmp_path)
    path = repo / STATUS
    path.write_text(json.dumps(dict(CONTRACT, actuation_status="ready")))
    assert git("add", STATUS).returncode == 0
    path.write_text(json.dumps(CONTRACT))
    result = git("commit", "-m", "invalid ready claim")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "required actuator structure" in result.stdout + result.stderr


@pytest.mark.parametrize("target", [STATUS, NET])
def test_not_ready_pressure_only_commit_accepted(tmp_path, target):
    repo, git = repo_fixture(tmp_path)
    path = repo / target
    path.write_text(path.read_text() + "\n")
    assert git("add", target).returncode == 0
    result = git("commit", "-m", "honest pressure-only change")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "NOT_READY" in result.stdout + result.stderr


@pytest.mark.parametrize("missing", [STATUS, NET, GATE,
                                     "scripts/check_prestretch_actuator_presence.py"])
def test_missing_index_input_refused(tmp_path, missing):
    repo, git = repo_fixture(tmp_path)
    assert git("rm", "--cached", missing).returncode == 0
    result = git("commit", "-m", "missing index input")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "prestretch-hook: REFUSED" in result.stdout + result.stderr


def test_staged_malformed_netlist_worktree_good_refused(tmp_path):
    repo, git = repo_fixture(tmp_path)
    path = repo / NET
    good = path.read_text()
    path.write_text("<export/>")
    assert git("add", NET).returncode == 0
    path.write_text(good)
    result = git("commit", "-m", "bad indexed artifact")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "prestretch: REFUSED" in result.stdout + result.stderr


@pytest.mark.parametrize("bad", [{}, dict(CONTRACT, safe_to_arm=True),
                               dict(CONTRACT, actuation_status="waived"),
                               dict(CONTRACT, schema_version=True)])
def test_invalid_declarations_refused(tmp_path, bad):
    repo, git = repo_fixture(tmp_path)
    (repo / STATUS).write_text(json.dumps(bad))
    result = subprocess.run([sys.executable, str(repo / GATE)], capture_output=True, text=True)
    assert result.returncode == 2, result.stdout + result.stderr


def test_explicit_release_rejects_actual_core(tmp_path):
    repo, git = repo_fixture(tmp_path)
    result = subprocess.run([sys.executable, str(repo / GATE), "--require-ready"],
                            capture_output=True, text=True)
    assert result.returncode == 1, result.stdout + result.stderr
    assert '"present_role_count": 0' in result.stdout
    assert "required actuator structure" in result.stdout


def test_presence_cannot_grant_release(tmp_path):
    from test_prestretch_actuator_presence import FIXTURE
    repo, git = repo_fixture(tmp_path)
    (repo / NET).write_text(FIXTURE)
    result = subprocess.run([sys.executable, str(repo / GATE), "--require-ready"],
                            capture_output=True, text=True)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "qualification contract not implemented" in result.stdout
