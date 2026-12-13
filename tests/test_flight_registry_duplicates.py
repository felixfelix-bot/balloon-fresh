"""Registry ownership must be exclusive before schematic emission."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "flight_registry_builder",
    ROOT / "tracker/hardware/schematics/flight_board/build_flight_sch.py",
)
assert SPEC is not None and SPEC.loader is not None
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


@pytest.mark.parametrize("first,second", [
    ("UNASSIGNED", "/CUT_FIRE"),
    ("/CUT_FIRE", "UNASSIGNED"),
    ("/CUT_FIRE", "/OTHER"),
    ("NC", "/CUT_FIRE"),
    ("-", "/CUT_FIRE"),
    ("N/A", "/CUT_FIRE"),
    ("NONE", "/CUT_FIRE"),
])
def test_registry_rejects_contradictory_pin_rows(tmp_path, first, second):
    registry = tmp_path / "conflict.reg"
    registry.write_text(
        f"# provenance\nU1.15 {first} # original\n"
        f"U1.15 {second} # conflicting\n"
    )
    with pytest.raises(ValueError, match=r"U1\.15.*line 2.*line 3"):
        BUILDER.v10_read_registry(registry)


def test_registry_accepts_consistent_rows_and_preserves_authority(tmp_path):
    registry = tmp_path / "consistent.reg"
    registry.write_text(
        "U1.15 /CUT_FIRE # authority A\n"
        "U1.15 /CUT_FIRE # authority B\n"
        "U1.16 UNASSIGNED # open question\n"
    )
    nets, netless = BUILDER.v10_read_registry(registry)
    assert nets == [("/CUT_FIRE", [("U1", "15")], "authority A; authority B")]
    assert netless == [("U1", "16", "open question")]


def test_v11_registry_has_unique_rows_and_retains_cut_assignments():
    path = ROOT / "tracker/hardware/connectivity/v11_pinmap.reg"
    rows = [line.split()[0] for line in path.read_text().splitlines()
            if line.strip() and not line.startswith("#")]
    assert len(rows) == len(set(rows)), "v11 registry repeats physical pins"
    nets, netless = BUILDER.v10_read_registry(path)
    assignments = {node: net for net, nodes, _ in nets for node in nodes}
    for pin, net in [("15", "/CUT_FIRE"), ("26", "/CUT_A1"), ("35", "/CUT_A0")]:
        assert assignments[("U1", pin)] == net
        assert not any((ref, p) == ("U1", pin) for ref, p, _ in netless)
    # This cleanup is not authority to close IO0 or Site C's open MCU assignments.
    assert ("U1", "27") not in assignments
    for net in ("/U_C_CS_N", "/U_C_BUSY", "/U_C_RESET_N", "/U_C_IRQ"):
        assert not any(ref == "U1" and name == net
                       for (ref, _), name in assignments.items())
