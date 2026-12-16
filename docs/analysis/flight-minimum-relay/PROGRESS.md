# Minimum-relay population selector milestone

Base: d4475a5f. Only the component-list API changes: `v11_components()`
retains legacy behavior; `variant="minimum-relay"` removes only U_C and
U_LORA1280, preserving all other tuples and order. Unknown variants raise
ValueError. Legacy has 101 unique references; minimum-relay has 99.
The inherited two-test file was extended with tuple/order equality and
unknown-variant rejection.

## Executed verification (repository root)

- `python3 -m unittest discover -s tracker/hardware/schematics/flight_board -p test_v11_minimum_relay.py -v`
  RED: 3 errors, unexpected `variant` keyword, exit 1.
  GREEN: 3 tests passed, exit 0.
- `python3 -m unittest discover -s tracker/hardware -p 'test_v11_*.py' -v`
  Found 0 tests (these are script gates, not unittest cases); not evidence of coverage.
- `python3 -m pytest tracker/hardware/test_board_regression.py -m fast -q`
  7 passed, 2 deselected.
- `python3 tracker/hardware/test_v11_cut_channels.py --self-test`
  PASS: all four poisoned designs rejected.
- `python3 tracker/hardware/test_v11_scap_adc.py --self-test`
  PASS: both poisoned fixtures rejected. This existing gate also exercised legacy
  regeneration: byte-identical sheet, ERC 9 against baseline 9. Git status
  confirmed no generated-artifact changes.

Before/after selector implementation, SHA256 of `json.dumps(v11_components()).encode()`
was identical: `2bada68c475a60e09b9b1d644f768a818d47ac7b30860f8ff792a404d6ff7df4`.

## Emission milestone (2026-12-12)

Opt-in `--variant minimum-relay` now generates a separate `minimum-relay/`
project, schematic and KiCad netlist; `--output-dir` can select another directory.
Connected and UNASSIGNED entries and placement columns exclude exactly U_C and
U_LORA1280. Only now-empty nets disappear. Shared libraries/tables, registry,
legacy artifacts and PCB are untouched. No MCU assignments added.

Executed from repository root:
- `python3 tracker/hardware/schematics/flight_board/test_v11_minimum_relay.py`:
  RED rc=1 (missing emission keyword); GREEN rc=0, 4 tests passed.
- `python3 -W ignore::ResourceWarning tracker/hardware/schematics/flight_board/test_v11_minimum_relay.py`:
  rc=0, 4 passed; real KiCad XML export proves all retained registry endpoint
  sets, exact 99-component set, deleted-site-only nets absent, and SHA256 parity
  for every pre-existing file in the schematic directory (excluding pycache).
- `python3 tracker/hardware/schematics/flight_board/build_v11_sch.py --variant minimum-relay`:
  rc=0, actual schematic and netlist emitted: 99 components, 87 named nets.
- `python3 -m pytest tracker/hardware/test_board_regression.py -m fast -q`:
  rc=0, 7 passed, 2 deselected.
- `python3 tracker/hardware/test_v11_scap_adc.py --self-test`:
  rc=0, both poisoned fixtures rejected; legacy regeneration byte-identical
  (`fa08730a7a5f` prefix); legacy ERC 9 against baseline 9.

KiCad reports annotation warnings on export; source generator also has inherited
ResourceWarnings. This milestone is source-only, not ERC-clean/fabrication-ready.
Actual visual comparison exported with `kicad-cli sch export svg -e` (rc=0)
and rasterized using `rsvg-convert` (rc=0). Same viewBox `155 35 270 110`,
1800 px wide: `visual/legacy-radio-crop.png` versus
`visual/minimum-relay-radio-crop.png`. Visual inspection confirms four drawn
radio sites before (fourth partly clipped), two after, with removed-site note.
The inherited full-sheet layout clips content beyond A2 and overlaps text;
these crops prove population changes, not whole-sheet legibility or readiness.
Full SVGs are reproducible exports, not committed. No PCB routing performed.
Generation and the 4-test suite rerun after replacing the stale removed-site
heading; both rc=0. Visual tools initially lacked cairosvg/fitz; system
rsvg-convert supplied the working raster path.

## U3 VTCXO correction (2026-12-12)

Minimum-relay ONLY now removes U3.13 from `/VTCXO_VNTC` and emits an
explicit no-connect at the actual symbol pin endpoint. Independently checked
NiceRF `docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf`, section 7,
page 6: pad 13 VTCXO is an output that can power an external TCXO. This
population has no external TCXO load. No GPIO substitution, registry edits,
legacy edits, shunt edits, or PCB changes were made.

Observed RED: the new exported-netlist assertion failed because U3.13 was
still net-assigned (4 tests, 1 failure). GREEN: all 4 tests pass, including
pin-coordinate explicit-NC assertion, every other retained net's exact node
set, and pre-existing-file hash preservation. The sole retained-pin parity
exception is explicitly asserted as exactly `{('U3', '13')}` on VTCXO_VNTC.
Real generation/export: 99 components, 86 named nets, 333 connected nodes.
Fast board regression: 7 passed, 2 deselected. Analog self-test: both poisoned
fixtures rejected; legacy regeneration hash remains `fa08730a7a5f`, ERC 9/9.

The unmodified netlist-pad-map gate still FAILS: 8 defects (previously 9).
All eight are R_SH1–R_SH4 pads 3/4 absent from their two-pad 2512 footprints.
U3.13 is now reported deliberately open. F33 pad-function semantics remain
unverified by that gate; passing this change is NOT fabrication readiness.
KiCad annotation warnings and inherited source text overlaps remain.

Actual KiCad SVG exports were cropped at identical viewBox `235 30 75 38`
and rasterized to `visual/u3-vtcxo-before.png` / `visual/u3-vtcxo-after.png`.
Both carry SOURCE ONLY / no PCB change headings. Visual inspection confirms
the old VTCXO_VNTC stub versus the new blue NC cross; pin 13 is readable,
though inherited central value/pin-label collisions remain outside this fix.
