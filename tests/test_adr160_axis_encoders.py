"""ADR-160 must stay on the record, in the index and in the delivery roadmap.

WHAT THIS GATE IS. A documentation-consistency gate for an operator instruction:
the tracker carries output-shaft angle feedback on both axes. It fails if the
decision record is deleted, unnumbered, missing from the generated index, or if
the roadmap stops naming it.

WHAT THIS GATE IS NOT. It does not inspect a board, a harness or firmware, and
it cannot. ADR-160 §6 requires bench verification (reference-angle comparison,
sensor-disconnect fault injection, backlash, loaded agreement) that no host test
can perform. A green run here means the requirement is still written down and
still reachable from the plan -- nothing more. Do not cite this test as evidence
that axis feedback is implemented.
"""
from __future__ import annotations

import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent.parent
ADR_DIR = REPO / "docs" / "adr"
ADR = ADR_DIR / "160-axis-encoders-measure-output-shaft.md"
INDEX = ADR_DIR / "INDEX.md"
ROADMAP = REPO / "docs" / "analysis" / "HARDWARE-DELIVERY-ROADMAP.md"


def test_adr_file_exists_and_is_numbered() -> None:
    assert ADR.is_file(), f"missing decision record: {ADR.relative_to(REPO)}"


def test_adr_records_operator_instruction_and_both_axes() -> None:
    text = ADR.read_text()
    # The operator's words, so the requirement is traceable to a person.
    assert "Please make sure that it's included in the thing we design" in text
    # Both axes, measured at the output shaft.
    assert "output" in text.lower() and "shaft" in text.lower()
    for axis in ("azimuth", "elevation"):
        assert axis in text.lower(), f"ADR-160 does not name the {axis} axis"
    # The record must keep saying what it does NOT close.
    assert "does not close any fabrication gate" in text


def test_adr_is_reachable_from_the_generated_index() -> None:
    assert re.search(r"^\|\s*160\s*\|", INDEX.read_text(), re.MULTILINE), \
        "ADR-160 is not in docs/adr/INDEX.md -- regenerate with scripts/gen_adr_index.py"


def test_roadmap_names_the_encoder_requirement() -> None:
    text = ROADMAP.read_text()
    assert "ADR-160" in text, "the delivery roadmap must reference the axis-feedback decision"
