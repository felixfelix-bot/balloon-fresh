"""Controls for tracker/hardware/netlist_pad_map.py.

Two properties, each with a positive and negative control so a change that breaks the
gate in either direction fails a NAMED test:

  A/B  resolution + pad existence  -- does the footprint the netlist names exist, and does
       every named pad number exist in it? Pads are a SET, so a footprint repeating "41"
       still has no pad 43.
  C    module function -- is each LoRa2021 pad on a net its vendor datasheet allows? The
       table is transcribed from the NiceRF V1.3 datasheet (§7, p.6) and from nothing else;
       the fixtures here are independent of the generator's constants.

Recovered in part from cron_d8efdb0f2869_20261211_130430's unlanded work; reworked onto
the shared S-expression reader. This gate proves resolution, pad existence and the
transcribed module functions. It does NOT prove ERC, DRC, schematic parity, routing or
fabrication readiness.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / 'tracker/hardware/netlist_pad_map.py'
PROJECT = ROOT / 'tracker/hardware/base_station'
LR_FP = PROJECT / 'library.pretty/LoRa2021_Castellated.kicad_mod'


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


# ---------------------------------------------------------------------------------------
# A/B: resolution and pad existence.
# ---------------------------------------------------------------------------------------
def test_real_phantom_pad_43_is_rejected(tmp_path):
    code, out = run(fixture(tmp_path, '43'))
    assert code == 1, out
    assert "pad '43'" in out and 'DOES NOT EXIST' in out


def test_last_numbered_pad_not_object_count(tmp_path):
    """41 exists and the fixture repeats it; 42 does not. A gate keyed on pad OBJECT
    count (3 objects) or on the highest number would accept 42 or 43."""
    code, out = run(fixture(tmp_path, '41'))
    assert code == 0 and 'PASS' in out, out
    for bad in ('42', '43'):
        code, out = run(fixture(tmp_path, bad))
        assert code == 1 and f"pad '{bad}'" in out, out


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
    """Kill the existence check and the phantom-pad defect must stop being seen."""
    source = GATE.read_text()
    mutant = tmp_path / 'mutant.py'
    mutant.write_text(source.replace('if r == ref and pin not in available:', 'if False:'))
    env = dict(os.environ, PYTHONPATH=str(GATE.parent))
    p = fixture(tmp_path, '43')
    result = subprocess.run([sys.executable, str(mutant), '--netlist', str(p)],
                            capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert run(p)[0] == 1


# ---------------------------------------------------------------------------------------
# C: LoRa2021 module function. Fixtures carry the vendor assignment from the datasheet,
# never the generator's mapping: a gate that agreed with the broken generator would pass
# the broken netlist, so the oracle has to come from somewhere else.
# ---------------------------------------------------------------------------------------
VENDOR = {'1': '+3V3_LR', '2': 'GND', '8': 'GND', '11': 'GND', '12': 'GND', '18': 'GND',
          '3': 'SPI1_MISO', '4': 'SPI1_MOSI', '5': 'SPI1_SCK', '6': 'LR1_CS_N',
          '7': 'LR1_BUSY', '14': 'LR1_RESET_N', '15': 'LR1_IRQ'}


def lr_netlist(tmp_path, mapping=None, ref='U_LR1', lib='local:LoRa2021_Castellated'):
    """Netlist for one tabled module, with a project-local library and the real footprint."""
    if mapping is None:
        mapping = VENDOR
    (tmp_path / 'library.pretty').mkdir(exist_ok=True)
    shutil.copyfile(LR_FP, tmp_path / 'library.pretty/LoRa2021_Castellated.kicad_mod')
    (tmp_path / 'fp-lib-table').write_text(
        '(fp_lib_table (lib (name "local") (type "KiCad") (uri "${KIPRJMOD}/library.pretty")))')
    nets = {}
    for pin, name in mapping.items():
        nets.setdefault(name, []).append((ref, pin))
    parts = ['(export (components (comp (ref "%s") (value "LoRa2021_Castellated") '
             '(footprint "%s"))) (nets ' % (ref, lib)]
    for i, (name, nodes) in enumerate(sorted(nets.items()), 1):
        parts.append('(net (code "%d") (name "%s") ' % (i, name))
        for r, pin in nodes:
            parts.append('(node (ref "%s") (pin "%s")) ' % (r, pin))
        parts.append(') ')
    parts.append('))')
    p = tmp_path / 'lr.net'
    p.write_text(''.join(parts))
    return p


def test_vendor_map_passes(tmp_path):
    code, out = run(lr_netlist(tmp_path))
    assert code == 0, out
    assert 'PASS' in out


def test_signal_on_a_ground_land_fails(tmp_path):
    """The v2 defect: LR1_IRQ on pad 8, which the datasheet bonds to module ground."""
    bad = dict(VENDOR)
    bad['8'], bad['15'] = 'LR1_IRQ', 'LR1_BUSY'
    code, out = run(lr_netlist(tmp_path, bad))
    assert code == 1, out
    assert 'pad 8 is GND per datasheet' in out and 'shorted to ground' in out


def test_ground_on_the_miso_land_fails(tmp_path):
    """The other half of the same defect: MISO pad 3 grounded."""
    bad = dict(VENDOR)
    bad['3'] = 'GND'
    code, out = run(lr_netlist(tmp_path, bad))
    assert code == 1, out
    assert 'pad 3 is MISO per datasheet' in out


def test_spi_bus_permuted_fails(tmp_path):
    """SCK/MOSI/MISO/NSS rotated one place -- what an SX1280 order produces. Power and
    ground still land correctly here, so only the name-token check can catch it."""
    bad = dict(VENDOR)
    bad.update({'3': 'SPI1_MOSI', '4': 'SPI1_SCK', '5': 'SPI1_MISO', '6': 'SPI1_BUSY',
                '7': 'LR1_CS_N'})
    code, out = run(lr_netlist(tmp_path, bad))
    assert code == 1, out
    assert 'pad 3 is MISO per datasheet but carries' in out
    assert 'pad 6 is CS / NSS per datasheet but carries' in out


def test_vtcxo_driven_from_a_rail_fails(tmp_path):
    """VTCXO (13) is a regulator OUTPUT; the ADR-149 board ties it to +3V3_MCU, which is
    the one part of that board this gate must not bless."""
    bad = dict(VENDOR)
    bad['13'] = '+3V3_MCU'
    code, out = run(lr_netlist(tmp_path, bad))
    assert code == 1, out
    assert 'pad 13 is VTCXO' in out and '+3V3_MCU' in out


def test_mandatory_pad_unconnected_fails(tmp_path):
    bad = {k: v for k, v in VENDOR.items() if k != '14'}   # reset left open
    code, out = run(lr_netlist(tmp_path, bad))
    assert code == 1, out
    assert 'pad 14 is SIGNAL per datasheet and MANDATORY' in out


def test_extra_assignment_to_an_omitted_antenna_pad_fails(tmp_path):
    """ADR-137 keeps RF off this laminate, so an antenna pad gaining a net is a defect,
    not an unremarked change."""
    bad = dict(VENDOR)
    bad['9'] = 'LR1_ANT_SUBGHZ'
    code, out = run(lr_netlist(tmp_path, bad))
    assert code == 1, out
    assert 'antenna port' in out


def test_recorded_deliberate_opens_are_reported_not_failed(tmp_path):
    code, out = run(lr_netlist(tmp_path))
    assert code == 0, out
    for pad in ('9', '10', '13', '16', '17'):
        assert f'pad {pad} ' in out and 'deliberately open' in out


def test_semantic_mutation_survives_power_and_ground(tmp_path):
    """Kill the name-token check and a permuted SPI bus reads as conformant: this is the
    blind spot that let the SX1280 map ship with every count-based gate green."""
    source = GATE.read_text()
    assert 'tokens_for' in source and 'whose name fits no such function' in source
    mutant = tmp_path / 'mutant.py'
    mutant.write_text(source.replace('if not any(t in name.upper() for t in tokens):',
                                     'if False:'))
    bad = dict(VENDOR)
    bad.update({'3': 'SPI1_MOSI', '4': 'SPI1_MISO'})
    p = lr_netlist(tmp_path, bad)
    env = dict(os.environ, PYTHONPATH=str(GATE.parent))
    result = subprocess.run([sys.executable, str(mutant), '--netlist', str(p)],
                            capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert run(p)[0] == 1


# ---------------------------------------------------------------------------------------
# THE REAL ARTEFACTS. The committed netlist and the generator that emits it must both
# pass the full gate; the generator is run here rather than read, so a hand-edited
# netlist cannot hide a generator regression.
# ---------------------------------------------------------------------------------------
def lr_shared_netlist(tmp_path, refs, vout_net):
    """Two or more tabled modules sharing one net on pad 13, each otherwise vendor-correct.

    Built from the vendor map rather than by editing another fixture's text: string
    surgery on a netlist produces phantom duplicate nodes, which the gate correctly
    REFUSES, and a REFUSAL is not the finding under test.
    """
    library = tmp_path / 'library.pretty'
    library.mkdir(exist_ok=True)
    shutil.copyfile(LR_FP, library / 'LoRa2021_Castellated.kicad_mod')
    # A two-pad passive so a LOAD can be placed on the shared net.
    (library / 'twopin.kicad_mod').write_text(
        '(footprint "twopin" (pad "1" smd rect) (pad "2" smd rect))')
    (tmp_path / 'fp-lib-table').write_text(
        '(fp_lib_table (lib (name "local") (type "KiCad") (uri "${KIPRJMOD}/library.pretty")))')
    comps = [(r, 'local:LoRa2021_Castellated') for r in refs]
    nets = {}
    for ref in refs:
        for pin, name in dict(VENDOR, **{'13': vout_net}).items():
            nets.setdefault(name, []).append((ref, pin))
    parts = ['(export (components ']
    for ref, lib in comps:
        parts.append('(comp (ref "%s") (value "LoRa2021_Castellated") (footprint "%s")) '
                     % (ref, lib))
    parts.append(') (nets ')
    for i, (name, nodes) in enumerate(sorted(nets.items()), 1):
        parts.append('(net (code "%d") (name "%s") ' % (i, name))
        for r, pin in nodes:
            parts.append('(node (ref "%s") (pin "%s")) ' % (r, pin))
        parts.append(') ')
    parts.append('))')
    p = tmp_path / 'shared.net'
    p.write_text(''.join(parts))
    return p


def test_two_regulator_outputs_tied_on_one_net_fail(tmp_path):
    """The v11 defect: /VTCXO_VNTC carried U3.13 and U_C.13 and nothing else -- two
    regulator OUTPUTS on one net, no load.

    The per-pad VOUT check cannot see this. Each pad on its own is a VOUT carrying a
    SIGNAL-class net, which produces the "external TCXO load" NOTE, so two outputs tied
    together are individually indistinguishable from two legitimate loads. Only a rule
    at NET level finds it. Datasheet LoRa2021 V1.3 s7: pad 13 VTCXO is an OUTPUT that
    powers an external TCXO; no LoRa2021 in this design drives another one.
    """
    p = lr_shared_netlist(tmp_path, ('U3', 'U_C'), 'VTCXO_VNTC')
    code, out = run(p)
    assert code == 1, out
    assert 'TWO OR MORE regulator OUTPUTS' in out and 'VTCXO_VNTC' in out


def test_vout_tie_rule_unit_positive_and_negative():
    """Drive the net-level rule directly: it must fire on two outputs on one net and stay
    silent for one output with a passive load, and for outputs on DIFFERENT nets.

    End-to-end is the wrong harness for the negative case: this gate independently
    requires LoRa2021 pad 13 to be OPEN (`assignments: 13` == the mandatory set), so any
    connected pad 13 also trips the module-count rule and the tie rule's own verdict
    would be untestable through the CLI. A separate finding records that tension.
    """
    sys.path.insert(0, str(GATE.parent))
    from netlist_pad_map import vout_ties
    vout = {('U3', '13'), ('U_C', '13'), ('U_D', '13')}

    def ties(net_nodes):
        problems = []
        vout_ties(net_nodes, vout, problems)
        return problems

    # Two outputs on one net: the v11 defect.
    p = ties({'/VTCXO_VNTC': [('U3', '13'), ('U_C', '13')]})
    assert len(p) == 1 and 'TWO OR MORE regulator OUTPUTS' in p[0], p
    # One output plus a passive load: legal, not flagged.
    assert ties({'/VTCXO_VNTC': [('U3', '13'), ('R_NTC1', '1')]}) == []
    # One output alone: legal.
    assert ties({'/VTCXO_VNTC': [('U3', '13')]}) == []
    # Two outputs on DIFFERENT nets: no tie.
    assert ties({'/A': [('U3', '13')], '/B': [('U_C', '13')]}) == []
    # Three outputs on one net is still one finding per net, not three.
    p = ties({'/V': [('U3', '13'), ('U_C', '13'), ('U_D', '13')]})
    assert len(p) == 1, p


def test_vout_tie_mutation_is_killed(tmp_path):
    """Kill the net-level rule and the v11 tie must stop being reported. Without this, a
    rule that never runs reads exactly like a rule that found nothing."""
    source = GATE.read_text()
    assert 'def vout_ties' in source and 'TWO OR MORE regulator OUTPUTS' in source
    mutant = tmp_path / 'mutant.py'
    mutant.write_text(source.replace('        if len(outs) >= 2:', '        if False:'))
    p = lr_shared_netlist(tmp_path, ('U3', 'U_C'), 'VTCXO_VNTC')
    env = dict(os.environ, PYTHONPATH=str(GATE.parent))
    result = subprocess.run([sys.executable, str(mutant), '--netlist', str(p)],
                            capture_output=True, text=True, env=env)
    assert 'TWO OR MORE regulator OUTPUTS' not in (result.stdout + result.stderr)
    assert 'TWO OR MORE regulator OUTPUTS' in run(p)[1]


# ---------------------------------------------------------------------------------------
# E: control nets must reach an MCU. This is a NET-ENDPOINT rule, not a module rule.
#
# `docs/analysis/HARDWARE-DELIVERY-ROADMAP.md` line 125 states the requirement in one
# sentence -- "every radio control net needs a real MCU endpoint" -- and until this rule
# nothing enforced it. Every existing check is satisfied by a net that leaves a module and
# stops: check_module sees a correctly-mapped NSS/RESET/BUSY/IRQ pad, the name-token check
# sees a name that fits the datasheet, and a single-node net is not even a pad-existence
# problem. So a radio wired to nothing scores identically to a radio wired to the MCU.
#
# Measured on `v11_flight.net` (2026-12-12, master d4475a5f): Site C (`U_C`, ADR-119) has
# FOUR such nets -- `/U_C_CS_N`, `/U_C_BUSY`, `/U_C_RESET_N`, `/U_C_IRQ` -- each carrying
# exactly one node, `U_C`'s own pad. `connectivity/OPEN-ITEMS.md` records them as
# "deliberate documented stubs" that "close when ADR-119 assigns GPIOs to site C control".
# A stub on a radio's chip-select is still a radio that cannot be commanded.
# ---------------------------------------------------------------------------------------
MCU_REFS = ('U_MCU', 'U1')          # the ESP32-S3, by ref, in the two generators


def test_control_net_with_no_mcu_endpoint_fails(tmp_path):
    """A radio control net that stops at the module is a dead radio, not a wired one.

    The netlist is otherwise vendor-correct: every pad lands where the datasheet says, so
    every existing rule passes it. Only an endpoint rule can see the difference.
    """
    mapping = dict(VENDOR)
    mapping['6'] = 'LR1_CS_N'   # NSS on pad 6, correct name, no MCU anywhere on the net
    p = lr_netlist(tmp_path, mapping, ref='U3')
    # Endpoint auditing requires an MCU in the design, but not on this control net.
    (tmp_path / 'library.pretty/mcu.kicad_mod').write_text(
        '(footprint "mcu" (pad "1" smd rect))')
    p.write_text(p.read_text().replace(
        '(components ',
        '(components (comp (ref "U_MCU") (footprint "local:mcu")) ', 1).replace(
        '(name "GND") ', '(name "GND") (node (ref "U_MCU") (pin "1")) ', 1))
    code, out = run(p)
    assert code == 1, out
    assert 'no MCU endpoint' in out, out
    assert 'LR1_CS_N' in out


def test_control_net_reaching_the_mcu_passes(tmp_path):
    """The negative control: the same net with a real MCU node must NOT be flagged.

    Without this, a rule that flags every control-class net would look like it works.
    """
    library = tmp_path / 'library.pretty'
    library.mkdir(exist_ok=True)
    shutil.copyfile(LR_FP, library / 'LoRa2021_Castellated.kicad_mod')
    (library / 'mcu.kicad_mod').write_text(
        '(footprint "mcu" ' + ' '.join('(pad "%d" smd rect)' % i for i in range(1, 42)) + ')')
    (tmp_path / 'fp-lib-table').write_text(
        '(fp_lib_table (lib (name "local") (type "KiCad") (uri "${KIPRJMOD}/library.pretty")))')
    nets = {}
    for pin, name in VENDOR.items():
        nets.setdefault(name, []).append(('U3', pin))
    nets['LR1_CS_N'].append(('U_MCU', '20'))
    nets['LR1_BUSY'].append(('U_MCU', '24'))
    nets['LR1_RESET_N'].append(('U_MCU', '25'))
    nets['LR1_IRQ'].append(('U_MCU', '19'))
    parts = ['(export (components '
             '(comp (ref "U3") (value "LoRa2021_Castellated") '
             '(footprint "local:LoRa2021_Castellated")) '
             '(comp (ref "U_MCU") (value "ESP32-S3") (footprint "local:mcu"))) (nets ']
    for i, (name, nodes) in enumerate(sorted(nets.items()), 1):
        parts.append('(net (code "%d") (name "%s") ' % (i, name))
        for r, pin in nodes:
            parts.append('(node (ref "%s") (pin "%s")) ' % (r, pin))
        parts.append(') ')
    parts.append('))')
    p = tmp_path / 'wired.net'
    p.write_text(''.join(parts))
    code, out = run(p)
    assert code == 0, out
    assert 'no MCU endpoint' not in out, out


def test_control_endpoint_rule_unit_positive_and_negative():
    """Drive the rule directly across the shapes that matter, including the ones that must
    stay silent: a rail, a ground, a passive-only net, and an RF net are not control nets."""
    sys.path.insert(0, str(GATE.parent))
    from netlist_pad_map import control_endpoint_gaps
    mcu = {'U_MCU', 'U1'}

    def gaps(net_nodes):
        problems = []
        control_endpoint_gaps(net_nodes, mcu, problems)
        return problems

    # The v11 Site C defect: four single-node control nets leaving one module.
    p = gaps({'/U_C_CS_N': [('U_C', '6')],
              '/U_C_BUSY': [('U_C', '7')],
              '/U_C_RESET_N': [('U_C', '14')],
              '/U_C_IRQ': [('U_C', '15')]})
    assert len(p) == 4, p
    assert all('no MCU endpoint' in x for x in p)

    # Control net reaching the MCU: silent.
    assert gaps({'/U3_CS_N': [('U3', '6'), ('U_MCU', '20')]}) == []
    # Control net reaching the MCU via an alternate MCU reference (U1 in v11): silent.
    assert gaps({'/F33_CS_N': [('U2', '13'), ('U1', '7')]}) == []
    # A control net interrupted by a series resistor is NOT a dead radio: two non-MCU
    # endpoints mean it goes somewhere. Only a single-node control net is reported.
    assert gaps({'/U3_CS_N': [('U3', '6'), ('R_S1', '1')]}) == []
    # Power, ground and RF are not control nets, however many nodes they have.
    assert gaps({'GND': [('U3', '2')], '+3V3': [('U3', '1')],
                 '/ANT_2G4': [('U3', '10')]}) == []


def test_control_endpoint_mutation_is_killed(tmp_path):
    """Kill the rule and the four v11 Site C nets must stop being reported."""
    source = GATE.read_text()
    assert 'def control_endpoint_gaps' in source and 'no MCU endpoint' in source
    anchor = ('        problems.append(\n'
              "            f'net {net!r} is a control net but carries one node ({ref}.{pad}) and '")
    assert source.count(anchor) == 1, 'endpoint mutation anchor must be unique'
    mutant = tmp_path / 'mutant_ep.py'
    mutant.write_text(source.replace(
        anchor, anchor.replace('problems.append(', 'if False: problems.append('), 1))
    code, out = run(tmp_path / 'nonexistent.net')
    assert code == 2, out        # refuses, as before -- proves we did not soften the gate
    # Now the real assertion: with the rule neutered, the v11 netlist loses these findings.
    p = PROJECT.parent / 'schematics/flight_board/v11_flight.net'
    env = dict(os.environ, PYTHONPATH=str(GATE.parent))
    result = subprocess.run([sys.executable, str(mutant), '--netlist', str(p)],
                            capture_output=True, text=True, env=env)
    mutant_out = result.stdout + result.stderr
    assert result.returncode == 1, mutant_out  # other real defects still fail the gate
    assert 'TWO OR MORE regulator OUTPUTS' in mutant_out, mutant_out
    assert '/U_C_CS_N' in run(p)[1] and 'no MCU endpoint' in run(p)[1]
    assert 'no MCU endpoint' not in mutant_out, mutant_out


def test_real_v11_netlist_reports_the_unwired_site_c(tmp_path):
    """The committed v11 sheet of record carries this defect today (ADR-119 Site C)."""
    code, out = run(PROJECT.parent / 'schematics/flight_board/v11_flight.net')
    assert code == 1, out
    for net in ('/U_C_CS_N', '/U_C_BUSY', '/U_C_RESET_N', '/U_C_IRQ'):
        assert net in out, out
    assert 'no MCU endpoint' in out


def test_real_v2_netlist_has_no_unwired_control_net():
    """v2 wires both radios to U_MCU, so this rule must be silent there -- the control
    that proves the rule is not simply reporting every control net in the project."""
    code, out = run(PROJECT / 'base_station_v2.net', '--require-refs', 'U_MCU,U_LR1,U_LR2')
    assert code == 0, out
    assert 'no MCU endpoint' not in out, out


def test_real_v11_netlist_reports_the_tied_outputs():
    """The committed v11 sheet of record carries this defect today. Asserting the real
    artefact keeps the control tied to the design, not to a fixture that cannot drift."""
    code, out = run(PROJECT.parent / 'schematics/flight_board/v11_flight.net')
    assert code == 1, out
    assert 'VTCXO_VNTC' in out
    assert 'TWO OR MORE regulator OUTPUTS' in out


def test_real_v2_netlist_resolves_and_every_pad_exists():
    code, out = run(PROJECT / 'base_station_v2.net', '--require-refs', 'U_MCU,U_LR1,U_LR2')
    assert code == 0, out


def test_generator_output_matches_the_committed_netlist(tmp_path):
    # The generator writes only the netlist; the project's library table and the
    # footprint land set beside it are what make its lib_ids resolve, so carry them.
    shutil.copytree(PROJECT / 'library.pretty', tmp_path / 'library.pretty')
    shutil.copyfile(PROJECT / 'fp-lib-table', tmp_path / 'fp-lib-table')
    script = tmp_path / 'gen_base_station_netlist_v2.py'
    shutil.copyfile(PROJECT / script.name, script)
    generated = subprocess.run([sys.executable, str(script)], cwd=tmp_path,
                               capture_output=True, text=True)
    assert generated.returncode == 0, generated.stdout + generated.stderr
    code, out = run(tmp_path / 'base_station_v2.net', '--require-refs', 'U_MCU,U_LR1,U_LR2')
    assert code == 0, out
    assert (tmp_path / 'base_station_v2.net').read_text() == \
        (PROJECT / 'base_station_v2.net').read_text(), \
        'committed v2 netlist has drifted from its generator'
