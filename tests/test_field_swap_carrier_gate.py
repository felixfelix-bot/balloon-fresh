"""Gate: FS1 must be CLOSED before any carrier connector enters the netlist.

The field-serviceability roadmap says, in prose, that connector selection (FS1) is
PARTIAL and that "no placement or routing may start before the remaining FS1 fields
are closed". A prose rule is not a gate: nothing stops a later commit from dropping
a connector part into the base-station netlist and thereby encoding an unverified
mated height, an unverified loaded-contact current, and an unproven A-vs-B keying
scheme as if they were design input.

This test enforces that rule mechanically and fails closed:

* It reads the FS1 record's own Status line. Anything other than a CLOSED status is
  treated as open.
* While FS1 is open, ANY carrier-connector part appearing in the base-station
  netlist fails the test, naming the part and the still-open FS1 findings.

It does not attempt to judge whether a given connector is good. It only refuses to
let unverified selection become layout.

Positive control: test_gate_is_not_vacuous injects a reviewed carrier reference with
a generic component identity and asserts the detector sees it. Generic, SSQ and
unknown-family substitutions are negative controls. Adding a new protected carrier
reference requires adding it to the reviewed CARRIER_REFS inventory in the same change.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FS1_RECORD = REPO / "docs/analysis/field-serviceability/CONNECTOR-SELECTION.md"
NETLIST = REPO / "tracker/hardware/base_station/base_station_v2.net"

# Reviewed component references reserved for removable carrier interfaces. A role,
# not a vendor/MPN list: substitutions and not-yet-known families fail closed.
CARRIER_REFS = frozenset({"J_CARRIER_A", "J_CARRIER_B", "J_CARRIER_TEST"})
FS1_STATUS_RE = re.compile(r"^Status:\s*FS1\s+(OPEN|PARTIAL|CLOSED|COMPLETE)\s*$", re.I)


def _fs1_text() -> str:
    return FS1_RECORD.read_text(encoding="utf-8")


def _fs1_status_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()
             if line.strip().lower().startswith("status:")]
    return lines[0] if len(lines) == 1 else ""


def _fs1_is_closed(text: str) -> bool:
    status = _fs1_status_line(text)
    match = FS1_STATUS_RE.fullmatch(status)
    return bool(match and match.group(1).upper() in ("CLOSED", "COMPLETE"))


def _open_findings(text: str) -> list[str]:
    """Pull the numbered unresolved findings, for a useful failure message."""
    out: list[str] = []
    in_block = False
    for line in text.splitlines():
        if re.match(r"^##\s*5?\.?\s*Unresolved", line.strip(), re.I) or "Unresolved findings" in line:
            in_block = True
            continue
        if in_block:
            if line.startswith("## "):
                break
            m = re.match(r"^\s*(\d+)\.\s+(.*\S)", line)
            if m:
                out.append(f"{m.group(1)}. {m.group(2)[:120]}")
    return out


def _carrier_refs(netlist_text: str) -> list[str]:
    hits = []
    for ref in CARRIER_REFS:
        match = re.search(r'\(ref\s+"' + re.escape(ref) + r'"\)', netlist_text)
        if match:
            hits.append(match.group(0))
    return hits


def test_fs1_record_exists_and_declares_a_status():
    text = _fs1_text()
    assert _fs1_status_line(text) and FS1_STATUS_RE.fullmatch(_fs1_status_line(text)), (
        "FS1 record has no Status line; the gate cannot decide whether selection "
        "is closed, so it fails closed"
    )


def test_netlist_carries_no_carrier_connector_while_fs1_open():
    fs1 = _fs1_text()
    if _fs1_is_closed(fs1):
        return  # Validated CLOSED/COMPLETE: execute and pass, never skip.
    carrier = _carrier_refs(NETLIST.read_text(encoding="utf-8"))
    if carrier:
        findings = _open_findings(fs1)
        detail = "\n  ".join(findings) if findings else "(findings list not parsed)"
        pytest.fail(
            "a carrier connector is present in base_station_v2.net while FS1 is not "
            "CLOSED. Placement/routing are blocked; unverified mated height, "
            "loaded-contact current and keying would become design input.\n"
            f"FS1 status: {_fs1_status_line(fs1)}\n"
            f"carrier references:\n  " + "\n  ".join(carrier) + "\n"
            f"still-open FS1 findings:\n  {detail}"
        )


@pytest.mark.parametrize("status", [
    "", "FS1 CLOSED?", "FS1 CLOSED pending approval",
    "FS1 COMPLETE — NOT COMPLETE", "FS1 CLOSED\nStatus: FS1 OPEN",
    "FS1 CLOSED\nStatus: FS1 CLOSED",
])
def test_invalid_status_is_rejected(status, tmp_path, monkeypatch):
    text = "Status: " + status
    assert not _fs1_is_closed(text)
    record = tmp_path / "fs1.md"
    record.write_text(text)
    monkeypatch.setitem(globals(), "FS1_RECORD", record)
    with pytest.raises(AssertionError):
        test_fs1_record_exists_and_declares_a_status()


def test_closed_fs1_gate_completes_without_skipping(tmp_path, monkeypatch):
    record = tmp_path / "fs1.md"
    record.write_text("Status: FS1 CLOSED\n")
    monkeypatch.setitem(globals(), "FS1_RECORD", record)
    try:
        test_netlist_carries_no_carrier_connector_while_fs1_open()
    except pytest.skip.Exception:
        pytest.fail("CLOSED must pass, not skip")


def test_gate_is_not_vacuous():
    """Positive control: reviewed carrier roles must be detectable."""
    injected = '(comp (ref "J_CARRIER_A") (value "Conn_02x08_Odd_Even"))'
    assert _carrier_refs(injected), "reviewed carrier reference matched nothing"


@pytest.mark.parametrize("value, footprint", [
    ("Conn_02x08_Odd_Even", "Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical"),
    ("SSQ-108-03-G-D", "Connector_Samtec:SSQ_2x08"),
    ("UNREVIEWED-FUTURE-PART", "Unknown_Vendor:Unknown_Family"),
])
def test_generic_and_unknown_carrier_parts_fail_closed(value, footprint):
    injected = f'(comp (ref "J_CARRIER_A") (value "{value}") (footprint "{footprint}"))'
    assert _carrier_refs(injected), "component identity must not bypass a reviewed carrier role"


def test_partial_status_is_not_treated_as_closed():
    """The specific regression that matters: PARTIAL must never read as CLOSED."""
    assert not _fs1_is_closed("Status: **FS1 PARTIAL — gate NOT closed.**")
    assert not _fs1_is_closed("Status: FS1 open")
    assert _fs1_is_closed("Status: FS1 CLOSED")
