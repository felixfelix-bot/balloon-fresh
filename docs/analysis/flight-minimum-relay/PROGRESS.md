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

## Deliberate boundary

Minimum-relay schematic NOT generated or visually inspected. No CLI, emission,
registry, layout, or output changes. No hardware/fabrication-readiness claim.
Actual visual verification remains mandatory when a schematic change is generated.
