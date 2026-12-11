"""Pad-existence controls; recovered from cron_d8efdb0f2869_20261211_130430.

The cron's unlanded tests/gate inspired these controls; no files there are modified.
This gate proves footprint resolution and pad existence, NOT electrical function.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / 'tracker/hardware/netlist_pad_map.py'


def fixture(tmp_path, pin='41', lib='local:module'):
    library = tmp_path / 'library.pretty'
    library.mkdir(exist_ok=True)
    (library / 'module.kicad_mod').write_text(
        '(footprint "module" (pad "1" smd rect) (pad "41" smd rect) (pad "41" smd rect))')
    (tmp_path / 'fp-lib-table').write_text(
        '(fp_lib_table (lib (name "local") (type "KiCad") (uri "${KIPRJMOD}/library.pretty")))')
    p = tmp_path / 'test.net'
    p.write_text(f'(export (components (comp (ref "U_MCU") (footprint "{lib}"))) '
                 f'(nets (net (code "1") (name "CLK") (node (ref "U_MCU") (pin "{pin}")))))')
    return p


def run(path, *args):
    r = subprocess.run([sys.executable, str(GATE), '--netlist', str(path), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_real_phantom_pad_43_is_rejected(tmp_path):
    code, out = run(fixture(tmp_path, '43'))
    assert code == 1, out
    assert "pad '43'" in out and 'DOES NOT EXIST' in out


def test_last_numbered_pad_not_object_count(tmp_path):
    code, out = run(fixture(tmp_path))
    assert code == 0 and 'PASS' in out, out
    code, out = run(fixture(tmp_path, '42'))
    assert code == 1 and "pad '42'" in out, out


def test_unknown_library_defect_c(tmp_path):
    code, out = run(fixture(tmp_path, lib='LoRa2021:LoRa2021_Castellated'))
    assert code == 1 and 'DOES NOT RESOLVE' in out, out


def test_declared_library_missing_item(tmp_path):
    code, out = run(fixture(tmp_path, lib='local:missing'))
    assert code == 1 and 'DOES NOT RESOLVE' in out, out


def test_missing_netlist_refuses(tmp_path):
    code, out = run(tmp_path / 'absent.net')
    assert code == 2 and 'REFUSED' in out, out


def test_missing_stock_install_refuses(tmp_path):
    code, out = run(fixture(tmp_path, lib='RF_Module:ESP32-S3-WROOM-1U'),
                    '--footprint-root', str(tmp_path / 'absent'))
    assert code == 2 and 'REFUSED' in out, out


def test_local_library_needs_no_stock_install(tmp_path):
    code, out = run(fixture(tmp_path), '--footprint-root', str(tmp_path / 'absent'))
    assert code == 0, out


def test_truncated_netlist_refuses(tmp_path):
    p = fixture(tmp_path)
    p.write_text(p.read_text()[:-1])
    code, out = run(p)
    assert code == 2 and 'REFUSED' in out, out


def test_trailing_garbage_refuses(tmp_path):
    p = fixture(tmp_path)
    p.write_text(p.read_text() + ' garbage')
    code, out = run(p)
    assert code == 2 and 'REFUSED' in out, out


def test_malformed_footprint_refuses(tmp_path):
    p = fixture(tmp_path)
    (tmp_path / 'library.pretty/module.kicad_mod').write_text('(footprint "bad"')
    code, out = run(p)
    assert code == 2 and 'REFUSED' in out, out


def test_required_ref_absent(tmp_path):
    code, out = run(fixture(tmp_path), '--require-refs', 'U_MCU,U_LR1')
    assert code == 1 and 'U_LR1: REQUIRED reference absent' in out, out


def test_orphan_node_refuses(tmp_path):
    p = fixture(tmp_path)
    p.write_text(p.read_text().replace('(node (ref "U_MCU")', '(node (ref "U_LOST")'))
    code, out = run(p)
    assert code == 2 and 'REFUSED' in out, out


def test_duplicate_connection_refuses(tmp_path):
    p = fixture(tmp_path)
    node = '(node (ref "U_MCU") (pin "41"))'
    p.write_text(p.read_text().replace(node, node + node))
    code, out = run(p)
    assert code == 2 and 'REFUSED' in out, out


def test_unreadable_library_table_refuses(tmp_path):
    p = fixture(tmp_path)
    (tmp_path / 'fp-lib-table').write_text('nonsense')
    code, out = run(p)
    assert code == 2 and 'REFUSED' in out, out


def test_alphanumeric_pad_supported(tmp_path):
    p = fixture(tmp_path, 'A1')
    (tmp_path / 'library.pretty/module.kicad_mod').write_text(
        '(footprint "module" (pad "A1" smd rect))')
    code, out = run(p)
    assert code == 0, out


def test_missing_pad_check_mutation_is_killed(tmp_path):
    # The same defect fixture must fail the red oracle if the essential check is disabled.
    source = GATE.read_text()
    mutant = tmp_path / 'mutant.py'
    mutant.write_text(source.replace('if r == ref and pin not in available:', 'if False:'))
    import os
    env = dict(os.environ, PYTHONPATH=str(GATE.parent))
    p = fixture(tmp_path, '43')
    result = subprocess.run([sys.executable, str(mutant), '--netlist', str(p)],
                            capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert run(p)[0] == 1


def test_index_hook_ignores_unstaged_repair(tmp_path):
    import shutil
    repo = tmp_path / 'repo'
    repo.mkdir()
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    hw = repo / 'tracker/hardware'
    project = hw / 'base_station'
    project.mkdir(parents=True)
    shutil.copyfile(GATE, hw / GATE.name)
    shutil.copyfile(ROOT / 'tracker/hardware/base_station/gen_base_station_schematic.py',
                    project / 'gen_base_station_schematic.py')
    p = fixture(project, '43')
    p.rename(project / 'base_station_v2.net')
    subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True)
    hook = ROOT / 'scripts/git-hooks/pre-commit-netlist-pads.py'
    def invoke():
        return subprocess.run([sys.executable, str(hook)], cwd=repo,
                              capture_output=True, text=True)
    bad = invoke()
    assert bad.returncode == 1 and "pad '43'" in bad.stdout, bad.stdout + bad.stderr
    target = project / 'base_station_v2.net'
    target.write_text(target.read_text().replace('(pin "43")', '(pin "41")'))
    assert invoke().returncode == 1  # unstaged fix must not hide staged defect
    subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True)
    good = invoke()
    assert good.returncode == 0, good.stdout + good.stderr
    subprocess.run(['git', '-C', str(repo), 'rm', '--cached', str(hw / GATE.name)], check=True)
    refused = invoke()
    assert refused.returncode == 2 and 'REFUSED' in refused.stdout, refused.stdout + refused.stderr


def test_real_v2_netlist_resolves_and_every_pad_exists():
    code, out = run(ROOT / 'tracker/hardware/base_station/base_station_v2.net',
                    '--require-refs', 'U_MCU,U_LR1,U_LR2')
    assert code == 0, out


def test_active_hook_entry_point_invokes_the_pad_gate():
    """A gate wired only into pre-commit-board-gates.py never runs on a real commit.

    core.hooksPath in this repo is .githooks, and .githooks/pre-commit did not call
    scripts/git-hooks/pre-commit-board-gates.py at all. The active entry point must name
    the pad gate explicitly, and must REFUSE if the gate file is gone.
    """
    hook = (ROOT / '.githooks/pre-commit').read_text()
    assert 'pre-commit-netlist-pads.py' in hook, \
        'the ACTIVE hook (.githooks/pre-commit) does not invoke the pad-existence gate'
    assert 'exit ' in hook.split('pre-commit-netlist-pads.py')[1][:400], \
        'the pad gate is invoked without propagating its exit status'


def test_real_commit_through_active_hook_refuses_phantom_pad(tmp_path):
    """Drive a REAL `git commit` through the shipped .githooks/pre-commit.

    Negative control: a staged netlist naming pad 43 (absent from the footprint) must be
    refused, and no commit created. Positive control: the identical commit with pad 41 is
    created, so the refusal is the phantom pad and not an unrelated hook failure.
    """
    import os
    import shutil
    repo = tmp_path / 'repo'
    repo.mkdir()
    env = dict(os.environ, TMPDIR=str(tmp_path), SKIP_FAB_GUARD='1')
    for key in ('GIT_INDEX_FILE', 'GIT_DIR', 'GIT_WORK_TREE'):
        env.pop(key, None)

    def git(*args):
        return subprocess.run(['git', *args], cwd=repo, env=env,
                              text=True, capture_output=True)

    def stage(rel):
        src, dst = ROOT / rel, repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    assert git('init').returncode == 0
    for key, value in (('user.name', 'Test'), ('user.email', 'test@example.invalid'),
                       ('core.hooksPath', '.githooks'), ('commit.gpgsign', 'false')):
        assert git('config', key, value).returncode == 0
    shutil.copytree(ROOT / 'scripts', repo / 'scripts')
    # The shipped hook chain also runs the regulator source gates, which REFUSE when their
    # inputs are absent from the index. They must be carried here or the fixture would block
    # for an unrelated reason and the control would prove nothing.
    for rel in ('.githooks/pre-commit',
                'tracker/hardware/netlist_pad_map.py',
                'tracker/hardware/base_station/gen_base_station_schematic.py',
                'tracker/hardware/base_station/gen_base_station_netlist_v2.py',
                'tracker/hardware/base_station/test_regulator_pinmap_v2.py',
                'tracker/hardware/base_station/fp-lib-table',
                'tracker/hardware/base_station/base_station_v2.net',
                'tests/test_netlist_v2_contract.py',
                'tests/test_base_station_v2_drev.py'):
        stage(rel)
    shutil.copytree(ROOT / 'tracker/hardware/base_station/library.pretty',
                    repo / 'tracker/hardware/base_station/library.pretty')
    assert git('add', '.').returncode == 0
    # Bootstrap with hooks off; every candidate below is a real normal commit.
    assert git('-c', 'core.hooksPath=/dev/null', 'commit', '-m', 'fixture').returncode == 0
    base = git('rev-parse', 'HEAD').stdout.strip()

    net = repo / 'tracker/hardware/base_station/base_station_v2.net'
    clean = net.read_text()
    # Add ONE node on a pad the module does not have and change nothing else, so the refusal
    # can only come from the pad gate (a real defect, not a contract or regulator failure).
    poisoned = clean.replace('  (nets\n',
                             '  (nets\n    (net (code "999") (name "PHANTOM_CLK")\n'
                             '      (node (ref "U_MCU") (pin "43"))\n    )\n')
    assert poisoned != clean and '(pin "43")' in poisoned

    net.write_text(poisoned)
    assert git('add', 'tracker/hardware/base_station/base_station_v2.net').returncode == 0
    blocked = git('commit', '-m', 'phantom pad')
    assert blocked.returncode != 0, 'a staged phantom pad was COMMITTED through the real hook'
    assert "pad '43'" in blocked.stdout + blocked.stderr, blocked.stdout + blocked.stderr
    assert git('rev-parse', 'HEAD').stdout.strip() == base, 'refused commit still moved HEAD'

    # Positive control: a whitespace-only edit is still a real staged change, and the same hook
    # chain must let it through. Without this half, a hook that refused EVERYTHING would pass.
    net.write_text(clean + '\n')
    assert git('add', 'tracker/hardware/base_station/base_station_v2.net').returncode == 0
    ok = git('commit', '-m', 'repair')
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert git('rev-parse', 'HEAD').stdout.strip() != base
