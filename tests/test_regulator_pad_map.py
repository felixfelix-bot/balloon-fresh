#!/usr/bin/env python3
"""Prove the U_REG board pad-map audit can PASS, FAIL, catch a stale ledger, and REFUSE.

Why a control set rather than a single green run: the audit's whole value is that it fails on
the defect that the source-level tests cannot see. A test that only asserts "the current tree
passes" would have passed just as happily on the broken boards that motivated it, because the
defect is in a board file, not in the check.

  C1  a synthetic board with the TI section 6 map                  -> PASS   (rc 0)
  C2  the pre-correction map AND no ledger entry                   -> FAIL   (rc 1)
  C3  the same board, ledgered, matching the recorded entry        -> PASS   (rc 0), prints KNOWN
  C4  the same board, ledgered, but the recorded map differs       -> FAIL   (rc 1) stale record
  C5  a compliant board that still has a ledger entry              -> FAIL   (rc 1) stale entry
  C6  a board path that does not exist                             -> REFUSE (rc 2)
  C7  a board with no U_REG                                        -> n/a    (rc 0)
  C8  each board of record fails iff still ledgered                -> FAIL/PASS
  C9  real ledger exactly covers remaining defects                 -> PASS
  C10 hook board list matches audit; C11/C12 stale/repaired commit controls
  C13 unknown ledger keys fail, whether audited or not (2 cases)
  C14 required U_REG cannot disappear, with/without ledger (2 cases)
  C15 C8/C9 accept partial and complete repair + ledger shrink (2 cases)

C2 retains an immutable synthetic defect negative control even after all real boards
are repaired. C8/C9 check current consistency without requiring defects to persist.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "tracker" / "hardware" / "regulator_pad_map.py"
LEDGER = ROOT / "tracker" / "hardware" / "regulator_pad_map_ledger.json"

CORRECT = {"1": "GND", "2": "VIN_PROT", "3": "REG_EN", "4": "GND", "5": "REG_FB",
           "6": "+5V_PCBA", "7": "REG_SW", "8": "REG_PG", "9": "GND"}
PRE_CORRECTION = {"1": "VIN_GS_PROT", "2": "GND", "3": "REG_SW", "4": "GND",
                  "5": "+5V_PCBA", "6": "GND", "7": "REG_EN", "8": "REG_PG", "9": "GND"}


def _pcbnew():
    for p in ("/usr/lib/python3/dist-packages",):
        if p not in sys.path:
            sys.path.insert(0, p)
    try:
        import pcbnew
        return pcbnew
    except Exception:                                              # noqa: BLE001
        return None


pytestmark = pytest.mark.skipif(_pcbnew() is None, reason="pcbnew unavailable")


def make_board(path: Path, pad_nets=None, with_ureg=True) -> Path:
    """Minimal real board: 20 x 20 outline, optional U_REG with the given pad->net table."""
    pcbnew = _pcbnew()
    b = pcbnew.BOARD()
    for (x1, y1, x2, y2) in ((0, 0, 20, 0), (20, 0, 20, 20), (20, 20, 0, 20), (0, 20, 0, 0)):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(int(pcbnew.FromMM(x1)), int(pcbnew.FromMM(y1))))
        s.SetEnd(pcbnew.VECTOR2I(int(pcbnew.FromMM(x2)), int(pcbnew.FromMM(y2))))
        s.SetLayer(pcbnew.Edge_Cuts)
        b.Add(s)

    nets = {}
    for name in set((pad_nets or {}).values()):
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n

    if with_ureg:
        fp = pcbnew.FOOTPRINT(b)
        fp.SetReference("U_REG")
        fp.SetFPID(pcbnew.LIB_ID("Package_SON", "WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm"))
        fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(10)), int(pcbnew.FromMM(10))))
        for num, net in (pad_nets or CORRECT).items():
            p = pcbnew.PAD(fp)
            p.SetNumber(num)
            p.SetShape(pcbnew.PAD_SHAPE_RECT)
            p.SetSize(pcbnew.VECTOR2I(int(pcbnew.FromMM(0.5)), int(pcbnew.FromMM(0.25))))
            p.SetLayerSet(pcbnew.LSET.AllCuMask())
            p.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(10)), int(pcbnew.FromMM(10))))
            if net in nets:
                p.SetNet(nets[net])
            fp.Add(p)
        b.Add(fp)

    b.BuildConnectivity()
    b.Save(str(path))
    return path


def run_gate(boards, ledger: Path = None, no_ledger=False, *, records=None):
    """Private ledger; records explicitly scopes synthetic fixtures, never inferred from keys.

    Production CLI has no scope override. Integration fixtures use real record paths.
    """
    env = dict(os.environ)
    if ledger is not None:
        # The gate reads its ledger from a fixed path inside the module. Redirect it by
        # running the module with a patched LEDGER through a tiny shim, so the real file is
        # never edited by a test.
        shim = (
            "import sys, pathlib, runpy\n"
            f"sys.path.insert(0, {str(GATE.parent)!r})\n"
            "import regulator_pad_map as m\n"
            f"m.LEDGER = pathlib.Path({str(ledger)!r})\n"
            f"m.ROOT = pathlib.Path({str(ROOT)!r})\n"
            + (f"m.BOARDS_OF_RECORD = {tuple(records)!r}\n" if records is not None else "")
            +
            f"sys.argv = ['regulator_pad_map.py'] + {boards!r}\n"
            "raise SystemExit(m.main(sys.argv[1:]))\n"
        )
        r = subprocess.run([sys.executable, "-c", shim], capture_output=True, text=True,
                           timeout=180, env=env)
    else:
        args = [sys.executable, str(GATE)] + boards
        if no_ledger:
            args.append("--no-ledger")
        r = subprocess.run(args, capture_output=True, text=True, timeout=180, env=env)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def write_ledger(path: Path, entries: dict) -> Path:
    path.write_text(json.dumps({"schema": 1, "known_defective": entries}))
    return path


def entry_for(nets: dict, defect="test entry") -> dict:
    """A ledger entry recording only the pads that actually disagree with TI section 6."""
    return {"defect": defect,
            "pads": {p: {"expected": CORRECT[p], "actual": v}
                     for p, v in nets.items() if v != CORRECT[p]},
            "blocker": "test"}


@pytest.fixture()
def boards(tmp_path):
    def _make(name, pad_nets=CORRECT, with_ureg=True):
        return str(make_board(Path(tmp_path) / name, pad_nets, with_ureg))
    return _make


def test_c1_correct_map_passes(boards, tmp_path):
    board = boards("correct.kicad_pcb")
    rc, out = run_gate([board], ledger=write_ledger(tmp_path / "l.json", {}))
    assert rc == 0, "C1: a TI-compliant pad map must PASS\n" + out
    assert "PASS" in out


def test_c2_pre_correction_map_fails_without_ledger(boards, tmp_path):
    board = boards("bad.kicad_pcb", PRE_CORRECTION)
    rc, out = run_gate([board], ledger=write_ledger(tmp_path / "l.json", {}))
    assert rc == 1, "C2: the pre-correction map must FAIL when not ledgered\n" + out
    for pad in ("1", "2", "3", "5", "6", "7"):
        assert f"pad {pad}:" in out, f"C2: pad {pad} must be named in the failure\n{out}"


def test_c3_ledgered_defect_passes_but_prints_known(boards, tmp_path):
    board = boards("bad.kicad_pcb", PRE_CORRECTION)
    led = write_ledger(tmp_path / "l.json", {board: entry_for(PRE_CORRECTION)})
    rc, out = run_gate([board], ledger=led, records=[board])
    assert rc == 0, "C3: an exactly-recorded known defect must not fail the run\n" + out
    assert "KNOWN" in out and "NOT order-ready" in out, out


def test_c4_ledger_recording_a_different_defect_fails(boards, tmp_path):
    board = boards("bad.kicad_pcb", PRE_CORRECTION)
    # Pretend the gate once measured pad 4 as REG_FB (the placed-only board's extra defect).
    led = write_ledger(tmp_path / "l.json",
                       {board: {"defect": "recorded earlier",
                                "pads": {**entry_for(PRE_CORRECTION)["pads"],
                                         "4": {"expected": "GND", "actual": "REG_FB"}}}})
    rc, out = run_gate([board], ledger=led, records=[board])
    assert rc == 1, "C4: a ledger that no longer describes the measurement must FAIL\n" + out
    assert "different defect" in out, out


def test_c5_stale_entry_on_a_compliant_board_fails(boards, tmp_path):
    board = boards("correct.kicad_pcb", CORRECT)
    led = write_ledger(tmp_path / "l.json", {board: entry_for(PRE_CORRECTION)})
    rc, out = run_gate([board], ledger=led, records=[board])
    assert rc == 1, "C5: a repaired board must force its ledger entry to be removed\n" + out
    assert "STALE" in out, out


def test_c6_missing_board_refuses(tmp_path):
    rc, out = run_gate([str(tmp_path / "nope.kicad_pcb")],
                       ledger=write_ledger(tmp_path / "l.json", {}))
    assert rc == 2, "C6: a missing board must REFUSE, never pass by absence\n" + out
    assert "REFUSED" in out


def test_c7_board_without_ureg_is_not_applicable(boards, tmp_path):
    board = boards("noureg.kicad_pcb", with_ureg=False)
    rc, out = run_gate([board], ledger=write_ledger(tmp_path / "l.json", {}))
    assert rc == 0, "C7: a board with no U_REG is not applicable, not a failure\n" + out
    assert "n/a" in out


def test_c8_real_boards_match_remaining_ledger_defects():
    """Strict audit must fail exactly the remaining ledgered boards, not repaired ones."""
    sys.path.insert(0, str(GATE.parent))
    import regulator_pad_map as m
    known = json.loads(LEDGER.read_text())["known_defective"]
    assert set(known) <= set(m.BOARDS_OF_RECORD)
    for rel in m.BOARDS_OF_RECORD:
        rc, out = run_gate([rel], no_ledger=True)
        assert rc == (1 if rel in known else 0), out
        assert ("pad map does not match" if rel in known else "PASS") in out, out


def test_c9_real_ledger_covers_the_real_defects():
    """The shipped ledger must describe today's boards exactly, or `--all` would fail."""
    rc, out = run_gate(["--all"], ledger=LEDGER)
    assert rc == 0, "--all with the shipped ledger must be clean\n" + out
    sys.path.insert(0, str(GATE.parent))
    import regulator_pad_map as m
    known = json.loads(LEDGER.read_text())["known_defective"]
    assert out.count("KNOWN") == len(known), out
    assert out.count("PASS") == len(m.BOARDS_OF_RECORD) - len(known), out


@pytest.mark.parametrize("audit_unknown", [False, True])
def test_c13_unknown_ledger_key_fails(boards, tmp_path, audit_unknown):
    good = boards("good.kicad_pcb")
    fourth = boards("fourth.kicad_pcb", PRE_CORRECTION)
    led = write_ledger(tmp_path / "l.json", {fourth: entry_for(PRE_CORRECTION)})
    rc, out = run_gate([fourth if audit_unknown else good], ledger=led,
                       records=[good])
    assert rc == 1, out
    assert "outside BOARDS_OF_RECORD" in out, out


@pytest.mark.parametrize("ledgered", [False, True])
def test_c14_required_ureg_cannot_disappear(boards, tmp_path, ledgered):
    board = boards("historical.kicad_pcb", with_ureg=False)
    led = write_ledger(tmp_path / "l.json",
                       {board: entry_for(PRE_CORRECTION)} if ledgered else {})
    rc, out = run_gate([board], ledger=led, records=[board])
    assert rc == 1, out
    assert "required U_REG missing" in out, out
    if ledgered:
        assert "STALE" in out, out


def test_c10_commit_gate_lists_the_same_boards_as_the_audit():
    """The hook keeps its own copy of the board list. If they drift, a board added to the
    audit silently stops being checked at commit time."""
    import ast
    src = (ROOT / "scripts" / "git-hooks" / "pre-commit-regulator-boards.py").read_text()
    hook_boards = None
    for node in ast.walk(ast.parse(src)):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "BOARDS_OF_RECORD"):
            hook_boards = tuple(ast.literal_eval(node.value))
    assert hook_boards is not None, "hook must declare BOARDS_OF_RECORD literally"
    sys.path.insert(0, str(GATE.parent))
    import regulator_pad_map as m
    assert hook_boards == tuple(m.BOARDS_OF_RECORD), (
        f"hook boards {hook_boards} != audit boards {tuple(m.BOARDS_OF_RECORD)}")


# ---------------------------------------------------------------------------------------------
# C11 exercises the COMMIT GATE itself, not the audit. The gate's board mode originally ran the
# audit only with --no-ledger, so a board that was REPAIRED and staged compliant committed
# cleanly while its ledger entry stayed behind, suppressing nothing and warning nobody -- the
# suppression would then only be caught by CI. Measured in a scratch repo on 2026-12-11:
# repaired board staged, entry still present -> git exited 0. The gate now runs both passes.
# ---------------------------------------------------------------------------------------------
def _git(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {cwd}:\n{r.stdout}{r.stderr}")
    return r


@pytest.fixture()
def repo(tmp_path):
    """A throwaway repo holding the real audit, ledger and gate, with the hook installed."""
    root = tmp_path / "repo"
    for rel in ("tracker/hardware/regulator_pad_map.py",
                "tracker/hardware/regulator_pad_map_ledger.json",
                "scripts/git-hooks/pre-commit-regulator-boards.py"):
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((ROOT / rel).read_text())
    hook = root / ".githooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("#!/bin/sh\nexec python3 scripts/git-hooks/pre-commit-regulator-boards.py\n")
    hook.chmod(0o755)

    def _make(name, pad_nets):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        make_board(p, pad_nets)
        return name

    _git(tmp_path, "init", "-q", str(root))
    _git(root, "config", "user.email", "t@t")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "core.hooksPath", ".githooks")
    return root, _make


def _commit(repo_root, msg, env=None):
    """Commit without --no-verify; returns (exit_code, combined output)."""
    e = dict(os.environ, **(env or {}))
    e.setdefault("TMPDIR", os.path.dirname(str(repo_root)))
    r = subprocess.run(["git", "commit", "-q", "-m", msg], cwd=repo_root,
                       capture_output=True, text=True, env=e)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_c11_commit_gate_refuses_a_repair_that_keeps_its_ledger_entry(repo):
    """C11: the gate must refuse a staged repair while its suppression entry still exists.

    This is the case that passed before the fix: board mode ran only `--no-ledger`, the
    repaired board was compliant so that pass returned 0, and the stale entry survived.
    """
    root, make = repo
    bad = make("tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb", PRE_CORRECTION)
    (root / "tracker/hardware/regulator_pad_map_ledger.json").write_text(
        json.dumps({"schema": 1, "known_defective": {bad: entry_for(PRE_CORRECTION)}}))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--no-verify", "-m", "base: defective + ledger entry")

    make(bad, CORRECT)                       # the board is repaired...
    _git(root, "add", bad)                   # ...and staged, with the entry still present
    rc, out = _commit(root, "repair without removing the entry")
    assert rc != 0, "C11: a repair that leaves its ledger entry must be refused\n" + out
    assert "STALE" in out, "C11: the refusal must name the stale entry, not just fail\n" + out


@pytest.mark.parametrize("repaired", [1, 3])
def test_c15_ci_accepts_repair_and_ledger_shrink(repo, monkeypatch, repaired):
    """Exercise C8/C9 themselves on partial and complete repairs, not just the audit."""
    root, make = repo
    sys.path.insert(0, str(GATE.parent))
    import regulator_pad_map as m
    entries = {}
    for i, rel in enumerate(m.BOARDS_OF_RECORD):
        make(rel, CORRECT if i < repaired else PRE_CORRECTION)
        if i >= repaired:
            entries[rel] = entry_for(PRE_CORRECTION)
    ledger = write_ledger(root / "tracker/hardware/regulator_pad_map_ledger.json", entries)
    monkeypatch.setitem(globals(), "ROOT", root)
    monkeypatch.setitem(globals(), "GATE", root / "tracker/hardware/regulator_pad_map.py")
    monkeypatch.setitem(globals(), "LEDGER", ledger)
    test_c8_real_boards_match_remaining_ledger_defects()
    test_c9_real_ledger_covers_the_real_defects()


def test_c12_commit_gate_accepts_a_repair_that_removes_its_entry(repo):
    """C12: the same repair, with the entry deleted in the same commit, must be accepted.

    Without this control C11 could be satisfied by refusing every repair outright."""
    root, make = repo
    bad = make("tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb", PRE_CORRECTION)
    led = root / "tracker/hardware/regulator_pad_map_ledger.json"
    led.write_text(json.dumps({"schema": 1, "known_defective": {bad: entry_for(PRE_CORRECTION)}}))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--no-verify", "-m", "base: defective + ledger entry")

    make(bad, CORRECT)
    led.write_text(json.dumps({"schema": 1, "known_defective": {}}))
    _git(root, "add", bad, "tracker/hardware/regulator_pad_map_ledger.json")
    rc, out = _commit(root, "repair and remove the entry")
    assert rc == 0, "C12: a repair that removes its entry must be accepted\n" + out
    assert "PASS" in out, out

