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
# 2026-12-11: .githooks/pre-commit now runs the pad-existence gate before these checks, and that
# gate REFUSES when its own inputs are absent from the index. A fixture that omits them would be
# refused for an unrelated reason, so every one of these real-commit controls must carry them.
PAD_GATE = "scripts/git-hooks/pre-commit-netlist-pads.py"
PAD_TOOL = "tracker/hardware/netlist_pad_map.py"
PAD_PARSER = "tracker/hardware/base_station/gen_base_station_schematic.py"
# The gate resolves lib_ids through the project's OWN fp-lib-table, so the fixture must carry
# that table AND the library directory it points at. Without them the gate falls back to the
# stock KiCad root, where no LoRa2021.pretty exists, and every candidate commit is refused for
# a missing-input reason instead of the defect under test.
PAD_TABLE = HW + "fp-lib-table"
PAD_LIBDIR = HW + "library.pretty"


def build_synthetic_stock(root):
    """A stand-in for /usr/share/kicad/footprints carrying only the parts this netlist uses.

    Deliberately NOT an empty directory: the netlist names ~15 stock lib_ids, and an empty
    root would make every candidate commit refuse on resolution -- the same unrelated-refusal
    trap this fixture already hit once. Pads are generated from the netlist's own pin numbers
    for each ref, so the gate still has to find the exact pad it is asked about.
    """
    import re
    net = (ROOT / NET).read_text()
    pads = {}
    for body in re.findall(r'\(net \(code "\d+"\)(.*?)\n    \)', net, re.S):
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)\)', body):
            pads.setdefault(ref, set()).add(pin)
    comps = dict(re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "[^"]*"\)\s*\(footprint "([^"]+)"\)', net))
    for ref, lib_id in comps.items():
        nick, item = lib_id.split(":", 1)
        if nick == "base_station_lib" or nick == "LoRa2021":
            continue  # declared in the project's own fp-lib-table; copied for real
        libdir = root / (nick + ".pretty")
        libdir.mkdir(parents=True, exist_ok=True)
        body = "".join('(pad "%s" smd rect (at 0 0) (size 1 1) (layers "F.Cu"))\n' % p
                       for p in sorted(pads.get(ref, ())))
        (libdir / (item + ".kicad_mod")).write_text('(footprint "%s"\n%s)\n' % (item, body))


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
    for name in (".githooks/pre-commit", GEN, NET, PINMAP, CONTRACT, DIODE,
                 PAD_GATE, PAD_TOOL, PAD_PARSER, PAD_TABLE):
        dst = repo / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dst)
    shutil.copytree(ROOT / PAD_LIBDIR, repo / PAD_LIBDIR)
    # The pad gate falls back to the STOCK KiCad root for any lib_id the project table does
    # not declare. CI's KiCad-free job has no /usr/share/kicad/footprints, where the gate
    # correctly REFUSES rather than passing -- which would refuse every candidate commit for
    # a missing-tooling reason instead of the defect under test. Supply a SYNTHETIC root
    # holding exactly the stock footprints this netlist names, so resolution is satisfiable
    # without KiCad while every named pad still has to exist.
    build_synthetic_stock(repo / "hermetic-footprints")
    env["NETLIST_PAD_FOOTPRINT_ROOT"] = str(repo / "hermetic-footprints")
    assert git("add", ".").returncode == 0
    # Only bootstrap bypasses hooks; every tested candidate is a real normal commit.
    assert git("-c", "core.hooksPath=/dev/null", "commit", "-m", "fixture").returncode == 0
    return repo, git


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
    assert (result.returncode == 0) == (not bad), output
    assert "regulator-hook:" in output, output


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
    assert (result.returncode == 0) == (not bad), output
    assert "regulator-hook:" in output, output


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
