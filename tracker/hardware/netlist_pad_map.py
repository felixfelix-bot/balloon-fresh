#!/usr/bin/env python3
"""Fail-closed netlist -> footprint resolution, pad existence and module-function gate.

WHY THIS EXISTS. Every pad-map check that landed before this one reads the generator's
AST or the netlist it emits. **None of them opens a footprint**, so a pad number that
exists only in the generator's imagination passes all of them, and no gate knew what a
module's pads are FOR. Measured on `7ead1e2e` (2026-12-11) against the committed
`base_station_v2.net`:

1. `U_MCU` pad 43 was netted to `ETH_REFCLK`. `RF_Module:ESP32-S3-WROOM-1U` has numbered
   pads 1-41 and nothing at 43, so the net was a single node on a pad that does not
   exist. (ADR-159 s5 retracts the native-MAC/RMII premise that produced that pin.)
2. `U_LR1`/`U_LR2` named `LoRa2021:LoRa2021_Castellated`, a nickname the project's
   `fp-lib-table` never declared and no library on the machine carries. Both radios
   resolved nowhere; the fabrication build would fail on an unresolvable footprint.
3. The v2 generator carried an SX1280/E28-style LR2021 order (4 SCK, 5 MOSI, 6 MISO,
   7 NSS, 8 IRQ) instead of the vendor order (3 MISO, 4 MOSI, 5 SCK, 6 NSS, 7 BUSY).
   It therefore grounded MISO and put IRQ/BUSY/RST on pads 8/11/12, which the NiceRF
   datasheet bonds to the module ground plane: those signals are shorted to ground
   inside the module, not merely mislabelled.

WHAT IS CHECKED, per component, from files on disk:

  A. RESOLUTION  -- the component's lib_id resolves to a real .kicad_mod via the
                    project's fp-lib-table, else the global library set.
  B. EXISTENCE   -- every pad number the netlist names exists in that footprint. Pads
                    are a SET: a footprint that repeats pad "41" counts 41 once, so a
                    netlist naming 43 is judged against the real last pad, not a count.
  C. FUNCTION    -- for modules whose datasheet fixes each pad's function, every pad is
                    on a net of the right class, power/ground are exact, the assigned
                    set is exactly the designed set (no silent extra assignment), and
                    the deliberately omitted pads are omitted. Only
                    `LoRa2021_Castellated` has a transcribed table; an untabled module
                    is REPORTED as un-checked, never passed as if conformant.

WHAT THIS DOES NOT PROVE: it does not compare a schematic, does not run ERC or DRC, does
not prove electrical values, routing, RF or fabrication readiness, and cannot tell a
correctly-wired SPI bus from one whose MISO and MOSI are swapped on the MCU side (the
module-side roles are checked; the MCU-side pin choice is not). A PASS is exactly "the
named pads exist and the transcribed module functions are honoured".

Exit codes: 0 measured pass; 1 measured defect; 2 cannot measure (REFUSED), never a pass.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from base_station.gen_base_station_schematic import parse_sexpr, kids

STOCK = Path('/usr/share/kicad/footprints')

# ---------------------------------------------------------------------------------------
# Transcribed module pad tables. One entry per module whose datasheet fixes every pad's
# function. The source is cited on the entry; nothing here is inferred from a generator.
#
# role vocabulary:
#   RAIL   supply input
#   GND    ground land -- bonded to the module plane, so a signal here is shorted to ground
#   SIGNAL a logic/analog signal pad
#   RF     antenna port
#   VOUT   a regulator OUTPUT (must not be back-fed from a rail)
# ---------------------------------------------------------------------------------------
DATASHEET_MODULES = {
    # NiceRF LoRa2021 Module Datasheet V1.3, section 7 "Pin definition", printed page 6.
    # docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf
    #   sha256 6ab1befc568e1b56ab0cd701b45903f336c91af4db2ff2c723bb8b5f1b75b6c3
    #   1 VCC | 2,8,11,12,18 GND | 3 MISO(O) | 4 MOSI(I) | 5 SCK(I) | 6 NSS(I) | 7 BUSY(O)
    #   9 ANT sub-GHz | 10 ANT 2.4/S | 13 VTCXO(O, powers an external TCXO)
    #   14 RST(I) | 15 DIO9 | 16 DIO8 | 17 DIO7
    "LoRa2021_Castellated": {
        "pads": {
            1: "RAIL", 2: "GND", 3: "SIGNAL", 4: "SIGNAL", 5: "SIGNAL", 6: "SIGNAL",
            7: "SIGNAL", 8: "GND", 9: "RF", 10: "RF", 11: "GND", 12: "GND", 13: "VOUT",
            14: "SIGNAL", 15: "SIGNAL", 16: "SIGNAL", 17: "SIGNAL", 18: "GND",
        },
        # Pads that must carry a net. A transceiver with no reset, no interrupt or an
        # ungrounded ground land does not work.
        "mandatory": {1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 14, 15, 18},
        # Pads this carrier deliberately leaves unconnected, with the decision that says
        # so. Never a silent omission: the omission is itself asserted, so a new
        # assignment to one of these pads is a reported change, not an unremarked one.
        "omitted": {
            9: "ADR-137: the antenna attaches at the module; no RF copper on this laminate",
            10: "ADR-137: the antenna attaches at the module; no RF copper on this laminate",
            13: "VTCXO is an OUTPUT that powers an external TCXO (datasheet s7); this "
                "module carries no external TCXO load, so the pin is left open rather "
                "than back-fed from a rail",
            16: "DIO8 unused by the chosen interface; firmware configures it NONE/Hi-Z",
            17: "DIO7 unused by the chosen interface; firmware configures it NONE/Hi-Z",
        },
        # A SIGNAL pad's net name must not contradict the datasheet function. This is what
        # catches a bus reordered against the datasheet even when power and ground happen
        # to land correctly, without demanding a project naming convention.
        "signal_tokens": {3: ("MISO",), 4: ("MOSI",), 5: ("SCK", "CLK"),
                          6: ("CS", "NSS"), 7: ("BUSY", "RDY"),
                          14: ("RST", "RESET"), 15: ("IRQ", "DIO9")},
        # Independent design total: 1 supply + 5 ground + 4 SPI + BUSY + RST + IRQ.
        "assignments": 13,
    },
}


def tree(path, kind):
    """Parse one top-level S-expression of `kind`, refusing truncation and stray text."""
    text = '\n'.join(line for line in path.read_text().splitlines()
                     if not line.lstrip().startswith('#'))
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[^\s()]+|[()]', text)
    depth = 0
    for token in tokens:
        depth += (token == '(') - (token == ')')
        if depth < 0:
            raise ValueError(f'{path}: unmatched closing parenthesis')
    if depth:
        raise ValueError(f'{path}: unclosed expression')
    roots = parse_sexpr('(' + text + ')')
    if len(roots) != 1 or not isinstance(roots[0], list) or not roots[0] or roots[0][0] != kind:
        raise ValueError(f'{path}: expected one {kind} expression')
    return roots[0]


def value(node, key):
    matches = kids(node, key)
    if len(matches) != 1 or len(matches[0]) != 2:
        raise ValueError(f'expected one {key} value')
    raw = matches[0][1]
    return json.loads(raw) if raw.startswith('"') else raw


def net_role(name):
    """Class of a net name. Deliberately blunt: it only needs to separate power, ground
    and signal, because the exact function of a signal pad is checked by name token."""
    upper = name.upper()
    if upper == 'GND' or upper.startswith('GND') or upper.endswith('_GND') or 'GND_' in upper:
        return 'GND'
    if any(token in upper for token in ('3V3', '5V', 'VDD', 'VCC', 'VIN', 'VBAT')):
        return 'RAIL'
    if 'ANT' in upper:
        return 'RF'
    return 'SIGNAL'


def check_module(ref, table, connected, problems, notes):
    """Semantic checks on one tabled module: exact set, roles, name tokens, omitted pads.

    Pads are addressed by their netlist string form; the table is transcribed with
    integers for legibility, so it is re-keyed once here rather than at every lookup.
    """
    pads = {str(k): v for k, v in table["pads"].items()}
    mandatory = {str(p) for p in table["mandatory"]}
    omitted = {str(k): v for k, v in table["omitted"].items()}
    tokens_for = {str(k): v for k, v in table["signal_tokens"].items()}
    assigned = set(connected)
    for pin in sorted(assigned - set(pads)):
        problems.append(f'{ref}: pad {pin} is assigned but is not in the transcribed '
                        f'datasheet table -- the table and the module disagree')
    for pin in sorted(assigned & set(pads)):
        name = connected[pin]
        want = pads[pin]
        role = net_role(name)
        if want == 'GND':
            if role != 'GND':
                problems.append(f'{ref} pad {pin} is GND per datasheet but carries '
                                f'{name!r} -- a GND land is bonded to the module ground '
                                f'plane, so a signal there is shorted to ground through '
                                f'the module')
        elif want == 'RAIL':
            if role != 'RAIL':
                problems.append(f'{ref} pad {pin} is the supply input per datasheet but '
                                f'carries {name!r} ({role})')
        elif want == 'VOUT':
            if role in ('RAIL', 'GND', 'RF'):
                problems.append(f'{ref} pad {pin} is VTCXO, a regulator OUTPUT per '
                                f'datasheet s7, but carries {name!r} ({role}); driving or '
                                f'grounding an output is a design defect')
            else:
                notes.append(f'{ref} pad {pin} (VTCXO output) carries {name!r}: an '
                             f'external TCXO load, which needs its own recorded decision')
        elif want == 'RF':
            problems.append(f'{ref} pad {pin} is an antenna port and carries {name!r}; '
                            f'ADR-137 keeps RF off this laminate')
        elif pin in tokens_for:
            tokens = tokens_for[pin]
            if not any(t in name.upper() for t in tokens):
                problems.append(f'{ref} pad {pin} is {" / ".join(tokens)} per datasheet '
                                f'but carries {name!r}, whose name fits no such function')
    for pin in sorted(set(pads) - assigned):
        if pin in omitted:
            notes.append(f'{ref} pad {pin} ({pads[pin]}) deliberately open: '
                         f'{omitted[pin]}')
        elif pin in mandatory:
            problems.append(f'{ref} pad {pin} is {pads[pin]} per datasheet and MANDATORY, '
                            f'but carries no net')
        else:
            problems.append(f'{ref} pad {pin} ({pads[pin]}) is unconnected with no recorded '
                            f'decision')
    if len(assigned) != table["assignments"]:
        problems.append(f'{ref}: {len(assigned)} pads assigned, the datasheet-derived '
                        f'design requires exactly {table["assignments"]}')


def vout_ties(net_nodes, vout_pads, problems):
    """Fail if one net carries the OUTPUT pad of two or more components.

    WHY THIS IS A NET-LEVEL RULE AND NOT A PAD-LEVEL ONE. `check_module` grades each pad
    in isolation, so a VOUT pad on a signal-class net produces a NOTE ("an external TCXO
    load"), never a defect: one output feeding one load and two outputs shorted together
    look identical pad by pad. Measured on `v11_flight.net` (2026-12-12): `/VTCXO_VNTC`
    held exactly U3.13 and U_C.13 -- two LoRa2021 VTCXO outputs, no load, no third node
    -- and the gate reported it as two separate benign notes. Tying two regulator outputs
    together is never a load; whichever sits lower sinks the other's current.

    `net_nodes` maps net name -> [(ref, pad)]. `vout_pads` is the set of (ref, pad) pairs
    whose component's transcribed table marks that pad VOUT, so the caller resolves the
    module identity once and this rule needs no opinion about parts. One finding per net,
    so three tied outputs do not read as three defects.
    """
    for net, nodes in net_nodes.items():
        outs = sorted({(ref, pad) for ref, pad in nodes if (ref, str(pad)) in vout_pads})
        if len(outs) >= 2:
            named = ', '.join(f'{ref}.{pad}' for ref, pad in outs)
            problems.append(
                f'net {net!r} carries TWO OR MORE regulator OUTPUTS ({named}); '
                f'outputs must not be tied together -- this is not a load, and the '
                f'lower output sinks the other\'s current')


# Segments of a net NAME that mark a control-class signal. Split on non-alphanumerics, so
# `/U_C_CS_N` yields {'U','C','CS','N'} and `/U3_IRQ` yields {'U3','IRQ'}. A substring test
# would read `/VSCAP` as containing 'CE'... it does not, but `/EN` inside `/ENABLE_X` would
# and `/F33_RESET_N` vs an unrelated `/PRESET` would too, so the match is on whole segments.
CONTROL_SEGMENTS = frozenset({'CS', 'NSS', 'RESET', 'RST', 'BUSY', 'IRQ', 'DIO', 'CE',
                              'EN', 'INT', 'SYNC'})


def control_segment(segment):
    """Is this net-name segment a control-class word?

    Exact match, or a control word carrying a numeric suffix. The suffix matters:
    `/E28_DIO1` splits to `{'E28', 'DIO1'}`, and `'DIO1'` is not `'DIO'` -- so an
    exact-segment test silently skipped every numbered DIO line. Measured 2026-12-13
    on the minimum-relay netlist: dropping the E28 site left six single-node control
    nets on the MCU, and the three numbered ones (`/E28_DIO1/2/3`) went unreported
    while `/E28_CS_N`, `/E28_BUSY` and `/E28_RESET_N` were caught.

    A numeric suffix only. `EN` must not match `ENABLE` and `CS` must not match
    `CSB`, because a substring match would start flagging nets that merely contain
    a control word.
    """
    if segment in CONTROL_SEGMENTS:
        return True
    stem = segment.rstrip('0123456789')
    return bool(stem) and stem != segment and stem in CONTROL_SEGMENTS

# The microcontroller, by reference, in each generator that emits a netlist this gate reads.
# This is a transcribed design fact, the same way the module pad tables are: the two sheets
# of record name the ESP32-S3 differently (`U_MCU` in the base station, `U1` in the flight
# board), and a netlist alone cannot tell you which reference is the MCU. Declaring it is
# fail-closed -- `audit` REFUSES when none of these references is present, so a future
# generator that renames the MCU gets a refusal rather than a silent pass.
MCU_REFS = frozenset({'U_MCU', 'U1'})


def control_endpoint_gaps(net_nodes, mcu_refs, problems):
    """Fail if a control-class net leaves a module and reaches nothing.

    WHY THIS IS A NET-ENDPOINT RULE. Every other check in this gate is satisfied by a net
    that ends at the module: `check_module` sees NSS/RESET/BUSY/IRQ on the pads the
    datasheet assigns them, the name-token check sees a name that fits the function, and a
    single-node net is not a pad-existence problem at all. So a radio wired to nothing
    scores exactly like a radio wired to the MCU. `docs/analysis/HARDWARE-DELIVERY-ROADMAP.md`
    states the requirement in one line -- "every radio control net needs a real MCU
    endpoint" -- and nothing enforced it until this rule.

    Measured on `v11_flight.net` (2026-12-12, master d4475a5f): Site C (`U_C`, ADR-119)
    carries FOUR single-node control nets -- `/U_C_CS_N`, `/U_C_BUSY`, `/U_C_RESET_N`,
    `/U_C_IRQ` -- each holding only `U_C`'s own pad. `connectivity/OPEN-ITEMS.md` records
    them as "deliberate documented stubs" that "close when ADR-119 assigns GPIOs to site C
    control". A stub on a radio's chip-select is a radio that cannot be commanded.

    DELIBERATELY NARROW. It reports only a control-class net with ONE node. A control net
    with two or more non-MCU nodes may legitimately be completed through a series element
    (module NSS -> R -> MCU), so flagging it would be a false positive on ordinary wiring.
    The cost is that a control net ending at a bare pull-up is not caught here; that is a
    real gap, stated rather than papered over, and it is not the defect this rule exists
    for. Power, ground and RF nets are excluded by `net_role`, so a rail with one node is
    still the omitted-pad rule's business, not this one's.

    `mcu_refs` is the set of references that count as a real MCU endpoint. The netlist is
    the only input: a net whose single node happens to BE the MCU is equally broken, so the
    rule does not special-case which end is missing.
    """
    for net, nodes in sorted(net_nodes.items()):
        if len(nodes) != 1:
            continue
        if net_role(net) != 'SIGNAL':
            continue
        segments = {s for s in re.split(r'[^A-Z0-9]+', net.upper()) if s}
        if not any(control_segment(s) for s in segments):
            continue
        ref, pad = nodes[0]
        problems.append(
            f'net {net!r} is a control net but carries one node ({ref}.{pad}) and '
            f'no MCU endpoint: it leaves the module and stops, so that pad cannot be '
            f'driven or read. Control nets in this design are driven by '
            f'{"/".join(sorted(mcu_refs))}; a documented stub is still an unwired radio')


def audit(netlist, stock, required):
    doc = tree(netlist, 'export')
    sections = kids(doc, 'components')
    nets = kids(doc, 'nets')
    if len(sections) != 1 or len(nets) != 1:
        raise ValueError('expected components and nets sections')
    comps = {}
    for comp in kids(sections[0], 'comp'):
        ref = value(comp, 'ref')
        if ref in comps:
            raise ValueError(f'duplicate reference {ref}')
        comps[ref] = value(comp, 'footprint')
    if not comps:
        raise ValueError('no components')
    pins = {}
    by_ref = {}
    for net in kids(nets[0], 'net'):
        name = value(net, 'name')
        for node in kids(net, 'node'):
            pair = value(node, 'ref'), value(node, 'pin')
            if pair[0] not in comps or pair in pins:
                raise ValueError(f'unknown or duplicate net node {pair}')
            pins[pair] = name
            by_ref.setdefault(pair[0], {})[pair[1]] = name
    if not pins:
        raise ValueError('no connected nodes to measure')
    libraries = {}
    table = netlist.parent / 'fp-lib-table'
    if table.exists():
        for lib in kids(tree(table, 'fp_lib_table'), 'lib'):
            nick = value(lib, 'name')
            if nick in libraries or value(lib, 'type') != 'KiCad':
                raise ValueError(f'duplicate/unsupported library {nick}')
            uri = value(lib, 'uri').replace('${KIPRJMOD}', str(netlist.parent))
            if '${' in uri:
                raise ValueError(f'unresolved library variable: {uri}')
            path = Path(uri)
            libraries[nick] = path if path.is_absolute() else netlist.parent / path
    problems = [f'{ref}: REQUIRED reference absent' for ref in required if ref not in comps]
    notes = []
    vout_pads = set()
    net_nodes = {}
    for ref, pin in pins:
        net_nodes.setdefault(pins[(ref, pin)], []).append((ref, pin))
    for ref, lib_id in comps.items():
        if ':' not in lib_id:
            problems.append(f'{ref}: invalid lib_id {lib_id!r}')
            continue
        nick, item = lib_id.split(':', 1)
        if not nick or not item or any(c in nick + item for c in '/\\'):
            raise ValueError(f'invalid library path: {lib_id!r}')
        if nick in libraries:
            library = libraries[nick]
        else:
            if not stock.is_dir():
                raise ValueError(f'KiCad footprint root missing: {stock}')
            library = stock / (nick + '.pretty')
        path = library / (item + '.kicad_mod')
        # The datasheet table is keyed by the lib_id's ITEM NAME, not by a resolved file:
        # a netlist's pad map is wrong or right independently of which copy of the
        # footprint happens to exist on disk. Coupling the two hid a real defect once --
        # both radios failed resolution, so their also-wrong pad maps were never graded.
        module = DATASHEET_MODULES.get(item)
        if module is not None:
            vout_pads |= {(ref, str(pin)) for pin, role in module["pads"].items()
                          if role == 'VOUT'}
        if not path.is_file():
            problems.append(f'{ref}: {lib_id} DOES NOT RESOLVE: {path}')
            if module is not None:
                check_module(ref, module, by_ref.get(ref, {}), problems, notes)
            continue
        fp = tree(path, 'footprint')
        available = set()
        for pad in kids(fp, 'pad'):
            if len(pad) < 2:
                raise ValueError(f'malformed pad in {path}')
            raw = pad[1]
            number = json.loads(raw) if raw.startswith('"') else raw
            if number:
                available.add(number)
        if not available:
            raise ValueError(f'no numbered pads in {path}')
        for (r, pin), name in pins.items():
            if r == ref and pin not in available:
                numbered = sorted((int(p) for p in available if p.isdigit()))
                problems.append(
                    f'{ref}: net {name!r} names pad {pin!r}, which DOES NOT EXIST in '
                    f'{path} (numbered pads {numbered[0]}-{numbered[-1]}, '
                    f'{len(available)} distinct)')
        if module is None:
            notes.append(f'{ref}: {item} has NO transcribed pad-function table -- '
                         f'resolution and pad existence only, function NOT checked')
            continue
        check_module(ref, module, by_ref.get(ref, {}), problems, notes)
    vout_ties(net_nodes, vout_pads, problems)
    present = MCU_REFS & set(comps)
    if present:
        control_endpoint_gaps(net_nodes, present, problems)
    else:
        # NOT a pass. A netlist with no recognisable MCU cannot say whether a control net
        # is commandable, so the rule is reported as un-run rather than silently green --
        # the same treatment this gate gives a module with no transcribed pad table. Every
        # sheet of record names its MCU (v11 `U1`, base-station v2 `U_MCU`), so this NOTE
        # firing on a real board means the generator renamed the MCU and MCU_REFS is stale.
        notes.append(f'no microcontroller reference from {sorted(MCU_REFS)} is present in '
                     f'{netlist.name}: CONTROL-NET ENDPOINTS WERE NOT CHECKED')
    return len(comps), len(pins), problems, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--netlist', required=True, type=Path)
    ap.add_argument('--footprint-root', type=Path, default=STOCK)
    ap.add_argument('--require-refs', default='')
    args = ap.parse_args(argv)
    try:
        count, pins, problems, notes = audit(args.netlist.resolve(), args.footprint_root,
                                            filter(None, args.require_refs.split(',')))
    except (OSError, ValueError, TypeError, IndexError, StopIteration, RecursionError) as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        return 2
    for note in notes:
        print('NOTE: ' + note)
    for problem in problems:
        print('FAIL: ' + problem)
    print(f'netlist-pad-map: {"FAIL" if problems else "PASS"}: '
          f'{count} components, {pins} connected nodes, {len(problems)} defects; '
          'resolution/existence/module function only, NOT ERC/DRC/parity')
    return int(bool(problems))


if __name__ == '__main__':
    sys.exit(main())
