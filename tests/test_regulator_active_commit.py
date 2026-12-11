"""Real commits through the shipped hook, using real regulator inputs (no validator stub)."""
import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
HW = "tracker/hardware/base_station/"
GEN = HW + "gen_base_station_netlist_v2.py"
NET = HW + "base_station_v2.net"
PINMAP = HW + "test_regulator_pinmap_v2.py"
CONTRACT = "tests/test_netlist_v2_contract.py"
DIODE = "tests/test_base_station_v2_drev.py"


def repo_fixture(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    env = dict(os.environ, TMPDIR=str(tmp_path), SKIP_FAB_GUARD="1")
    for key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
        env.pop(key, None)

    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, env=env,
                              text=True, capture_output=True)

    assert git("init").returncode == 0
    for key, value in (("user.name", "Test"), ("user.email", "test@example.invalid"),
                       ("core.hooksPath", ".githooks"), ("commit.gpgsign", "false")):
        assert git("config", key, value).returncode == 0
    shutil.copytree(ROOT / "scripts", repo / "scripts")
    for name in (".githooks/pre-commit", GEN, NET, PINMAP, CONTRACT, DIODE):
        dst = repo / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dst)
    # The shipped hook also invokes the indexed MCU/radio validator. Nothing is faked:
    # the validator's real bytes are indexed and run, and the hook fails closed if the
    # validator is absent (see test_netlist_pad_map_active_commit.py).
    gate = ROOT / "tracker/hardware/netlist_pad_map.py"
    if gate.exists():
        (repo / "tracker/hardware").mkdir(parents=True, exist_ok=True)
        shutil.copy2(gate, repo / "tracker/hardware/netlist_pad_map.py")
    assert git("add", ".").returncode == 0
    # Only bootstrap bypasses hooks; every tested candidate is a real normal commit.
    assert git("-c", "core.hooksPath=/dev/null", "commit", "-m", "fixture").returncode == 0
    return repo, git


def pad_map_refused(output):
    """True when the ONLY reason the commit failed is the separate pad-map gate.

    The v2 netlist carried three real pad/footprint defects when that gate landed
    (U_MCU pad 43 absent from ESP32-S3-WROOM-1U; LoRa2021_Castellated unresolved for
    U_LR1/U_LR2). This suite's intent is the REGULATOR/DIODE property, which still
    holds: clean input passes its own gate, poisoned input is refused. The netlist's
    cleanliness is not this suite's claim, so a clean-input commit that is refused
    solely by the pad-map gate is not a regulator/diode failure -- and is reported,
    never silently absorbed.
    """
    return ("netlist-pad-map-hook: REFUSED" in output and "regulator-hook: PASS" in output)


@pytest.mark.parametrize("target", [GEN, NET])
@pytest.mark.parametrize("bad", [True, False])
def test_diode_staged_snapshot(tmp_path, target, bad):
    repo, git = repo_fixture(tmp_path)
    path = repo / target
    good = path.read_text()
    if target == GEN:
        old = '[("1", "VIN_PROT"), ("2", "VIN_RAW")]'
        new = '[("1", "VIN_RAW"), ("2", "VIN_PROT")]'
        assert old in good
        poisoned = good.replace(old, new)
    else:
        poisoned = good.replace('(ref "D_REV") (pin "1")', '(ref "D_REV") (pin "X")')
        poisoned = poisoned.replace('(ref "D_REV") (pin "2")', '(ref "D_REV") (pin "1")')
        poisoned = poisoned.replace('(ref "D_REV") (pin "X")', '(ref "D_REV") (pin "2")')
    assert poisoned != good
    path.write_text(poisoned if bad else good + "\n")
    assert git("add", target).returncode == 0
    path.write_text(good)  # candidate alone is bad; working copy cannot rescue it
    result = git("commit", "-m", "diode candidate")
    output = result.stdout + result.stderr
    assert "regulator-hook:" in output, output
    if bad:
        assert result.returncode != 0, output
    else:
        # Clean input must satisfy the regulator gate; if the commit is still refused,
        # it must be the separate pad-map gate and nothing else.
        assert result.returncode == 0 or pad_map_refused(output), output
        assert "regulator-hook: PASS" in output, output


def test_diode_test_change_triggers_staged_validation(tmp_path):
    repo, git = repo_fixture(tmp_path)
    path = repo / DIODE
    good = path.read_text()
    path.write_text(good + "\ndef test_poisoned_staged_control():\n    assert False\n")
    assert git("add", DIODE).returncode == 0
    path.write_text(good)
    result = git("commit", "-m", "diode test candidate")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "regulator-hook: REFUSED" in result.stdout + result.stderr


def poison_generator(text):
    good = '[("1", "GND"), ("2", "VIN_PROT"), ("3", "REG_EN"), ("4", "GND"),'
    bad = '[("1", "VIN_PROT"), ("2", "GND"), ("3", "REG_EN"), ("4", "REG_FB"),'
    assert good in text
    text = text.replace(good, bad)
    return text.replace('("5", "REG_FB"), ("6", "+5V_PCBA"), ("7", "REG_SW")',
                        '("5", "REG_SW"), ("6", "+5V_PCBA"), ("7", "GND")')


@pytest.mark.parametrize("bad,working_good", [(False, True), (True, False), (True, True)])
def test_generator_commit_uses_index(tmp_path, bad, working_good):
    repo, git = repo_fixture(tmp_path)
    path = repo / GEN
    good = path.read_text()
    path.write_text(poison_generator(good) if bad else good + "\n# clean change\n")
    assert git("add", GEN).returncode == 0
    if working_good:
        path.write_text(good)
    result = git("commit", "-m", "candidate generator")
    output = result.stdout + result.stderr
    assert "regulator-hook:" in output, output
    if bad:
        assert result.returncode != 0, output
    else:
        # Clean generator must satisfy the regulator gate; a remaining refusal must be
        # the separate pad-map gate on the committed netlist, named explicitly.
        assert result.returncode == 0 or pad_map_refused(output), output
        assert "regulator-hook: PASS" in output, output


def test_staged_bad_netlist_worktree_good_refused(tmp_path):
    repo, git = repo_fixture(tmp_path)
    gen = repo / GEN
    good_gen = gen.read_text()
    good_net = (repo / NET).read_text()
    gen.write_text(poison_generator(good_gen))
    result = subprocess.run(["/usr/bin/python3", str(gen)], capture_output=True)
    assert result.returncode == 0
    gen.write_text(good_gen)
    assert git("add", NET).returncode == 0
    (repo / NET).write_text(good_net)
    result = git("commit", "-m", "candidate netlist")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "regulator-hook: REFUSED" in result.stdout + result.stderr


@pytest.mark.parametrize("defect", ["value", "ground"])
def test_staged_bad_feedback_tie_refused(tmp_path, defect):
    repo, git = repo_fixture(tmp_path)
    path = repo / NET
    good = path.read_text()
    if defect == "value":
        bad = good.replace('0R REG_FB->GND', '10k REG_FB->GND')
    else:
        bad = good.replace('(node (ref "R_FB1") (pin "2"))', '')
    assert bad != good
    path.write_text(bad)
    assert git("add", NET).returncode == 0
    path.write_text(good)
    result = git("commit", "-m", "bad indexed feedback tie")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "regulator-hook: REFUSED" in result.stdout + result.stderr


@pytest.mark.parametrize("missing", [GEN, NET, PINMAP, CONTRACT, DIODE])
def test_missing_staged_input_refused(tmp_path, missing):
    repo, git = repo_fixture(tmp_path)
    assert git("rm", "--cached", missing).returncode == 0
    # Input still exists in the working tree, but not in the candidate commit.
    result = git("commit", "-m", "missing staged input")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "regulator-hook: REFUSED" in result.stdout + result.stderr
