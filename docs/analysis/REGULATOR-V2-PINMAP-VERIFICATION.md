# Regulator v2 pin-map verification — PR #801

Date: 2026-12-10. Scope: source and netlists only, not hardware qualification.

## Corrected claims

The legacy `test_regulator_pinmap.py` correctly covers the legacy generator and
v1 netlist. It never exercised v2: this was a coverage gap, not a copied bad map.
VOS pad 6 was correct before the repair and is unchanged. The unsafe mapping
does not by itself prove a guaranteed internal short or damage mechanism.
The first emitted-netlist RED was a harness SyntaxError and is not accepted as
negative-control evidence. The following fresh run uses the corrected six tests.

## Measured local results

- Isolated old generator + old netlist at `10ad99f8a8f9fa931e3f376184c40543aac85bd4`:
  **6 run, 5 failures, 0 errors, exit 1**. Both emitted and committed netlist
  failures show the non-empty wrong U_REG map, not a harness/parser failure.
  The known-bad-map inequality control passes; all five checks of old inputs fail.
- Current source/artifact: **6 run, OK, exit 0**.
- Legacy tests: **3 run, OK, exit 0**.
- `python3 -m pytest tests/test_adr_numbering.py -q`: **3 passed, exit 0**.
- `python3 scripts/param_ssot_check.py`: **PASS, exit 0**.

Full RED/GREEN output: `regulator-v2-pinmap-red.log` and
`regulator-v2-pinmap-green.log` beside this report.

## Reproduce from repository root

Set TMPDIR to a scratch directory you own, then run this Python program. It only
writes isolated temporary copies; it never replaces the live generator/netlist.
Read the individual assertion failures, not just the nonzero exit code.

```python
import os, shutil, subprocess, tempfile
from pathlib import Path
root = Path.cwd()
hw = root / "tracker/hardware/base_station"
old = "10ad99f8a8f9fa931e3f376184c40543aac85bd4"
with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as td:
    d = Path(td)
    shutil.copy2(hw / "test_regulator_pinmap_v2.py", d)
    for name in ("gen_base_station_netlist_v2.py", "base_station_v2.net"):
        (d / name).write_bytes(subprocess.check_output(
            ["git", "show", f"{old}:tracker/hardware/base_station/{name}"]))
    p = subprocess.run(["/usr/bin/python3", str(d / "test_regulator_pinmap_v2.py")])
    assert p.returncode == 1, p.returncode
subprocess.run(["/usr/bin/python3", str(hw / "test_regulator_pinmap_v2.py")], check=True)
```

Additional commands:

```sh
/usr/bin/python3 tracker/hardware/base_station/test_regulator_pinmap.py
python3 -m pytest tests/test_adr_numbering.py -q
python3 scripts/param_ssot_check.py
```

## Still pending

Review, merge and post-merge verification remain pending. Actual staged-index
pre-commit enforcement is missing; the CI step does not implement that contract.
Fixed-output FB path, enable bias, supply limits, board/netlist parity, ERC/DRC
and physical qualification need their own evidence. No PCB is changed by this
correction and no readiness gate is waived.
