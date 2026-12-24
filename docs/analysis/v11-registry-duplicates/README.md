# v11 duplicate registry cleanup

Base: detached HEAD `d4475a5fb6ce570998b5f114812538fbdbf48b04`.
`git fetch origin --quiet` succeeded (existing gc/unreachable-object warning).
`git rev-parse HEAD origin/master` returned that same hash twice;
`git rev-list --left-right --count HEAD...origin/master` returned `0 0`.

## Findings and scope

The shared parser `tracker/hardware/schematics/flight_board/build_flight_sch.py`
(`v10_read_registry`) accepted a pin in both its assigned-net buckets and its
netless list. The v11 registry had exactly three repeated physical pin keys:
U1.15, U1.26 and U1.35. Its original 414 rows described 411 unique pins.

DECISIONS:
- Remove only those three inherited UNASSIGNED rows; leave cross-reference comments.
  Preserve the assigned rows and authority comments in the generated scope-item-3
  block verbatim. Source authority is `tracker/hardware/v11_cut_channels.json`
  through `tracker/hardware/build_v11_cut.py`; the cut gate proves this block is
  still byte-identical to its generator. No cut-net assignment was invented.
- Reject contradictory ownership in the shared parser, regardless of row order,
  including all supported netless spellings and two different assigned nets.
  Diagnostics name the pin, registry path and both line numbers. Consistent
  assigned duplicates remain compatible and preserve their authority notes.
- Do not change IO0: v10 `connectivity/v10_pinmap.reg` assigns U1.27 to /IO0
  (citing 321617cd/ADR-150), while v11 retains UNASSIGNED. ADR-121 OPEN-16 records
  the earlier unresolved pad identity. This is separate source drift, not a
  duplicate row, and requires a separately evidenced resolution. Site C's four
  control nets still have no U1 endpoints; none were added.

The registry's UNASSIGNED inventory is now 48 instead of 51.
Regenerating `tracker/hardware/schematics/flight_board/v11_flight.kicad_sch`
changed only two provenance/count text lines; no electrical schematic objects
changed. The emitter already avoided drawing an NC over an assigned pin, but
that did not make the contradictory source representation valid.

## Reproduction and real logs

From repository root:

```
python3 -m pytest tests/test_flight_registry_duplicates.py -q
python3 -m pytest tests/test_flight_registry_duplicates.py tests/test_netlist_pad_map.py -q
python3 tracker/hardware/schematics/flight_board/build_v11_sch.py
python3 tracker/hardware/test_v11_cut_channels.py
python3 tracker/hardware/test_v11_cut_channels.py --self-test
python3 tracker/hardware/test_v11_scap_adc.py
python3 tracker/hardware/test_v11_scap_adc.py --self-test
```

Logs in this directory:
- `red-parser.log`: 7 failures (DID NOT RAISE), 1 compatibility pass, before parser fix.
- `green-parser.log`: 8 passed after parser fix.
- `red-registry.log`: 1 failure, 8 passes before registry consolidation.
- `red-generator.log`: real v11 generation refused the original conflict at lines 47/487.
- `green-tests.log`: 46 passed including existing netlist-pad-map tests.
- `green-generator.log`: generation succeeded; 91 nets, 48 netless registry entries.
- `cut-channels-normal.log`, `scap-adc-normal.log`: normal gates exit 0.
- `cut-channels.log`, `scap-adc.log`: self-tests exit 0; their deliberate poison
  failures are expected and prove rejection, not normal-design regressions.

The analog gate proves registry/netlist parity in both directions and deterministic
regeneration. ERC still has 9 inherited violations; these tests are not proof of
ERC-clean, fab-ready or routed hardware. No board files, ADRs or existing
netlist-pad-map edits were changed by this task. No commit was made.
