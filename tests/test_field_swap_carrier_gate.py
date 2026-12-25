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

Positive control: test_gate_is_not_vacuous injects a known connector reference into
a copy of the netlist and asserts the detector sees it, so the gate cannot silently
pass because its regex rotted. The red-path was also exercised by appending a real
connector component to the netlist on disk and confirming exit status 1.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FS1_RECORD = REPO / "docs/analysis/field-serviceability/CONNECTOR-SELECTION.md"
NETLIST = REPO / "tracker/hardware/base_station/base_station_v2.net"

# Connector families/MPNs a carrier interface could plausibly be built from.
# Deliberately broad: a false positive is cheap (a human reads the message), a
# false negative lets unverified selection reach fabrication.
CARRIER_PATTERNS = tuple(
    re.compile(p, re.I)
    for p in (
        r"\bM80-\d",          # Harwin Datamate J-Tek male
        r"\bM83-\d",          # Harwin Datamate J-Tek variants
        r"\bM80-\s*5\d{5}",   # Harwin carrier male, explicit
        r"\bTSW-\d",          # Samtec TSW header (rejected, but must stay detectable)
        r"\bSSW-\d",          # Samtec SSW socket
        r"\bIPL1-\d",         # Samtec IPL1
        r"\bM20-\d",          # Harwin M20
        r"DF40",              # Hirose mezzanine family
    )
)

FS1_CLOSED_RE = re.compile(r"\bFS1\s*[:\-—]?\s*(CLOSED|COMPLETE)\b", re.I)


def _fs1_text() -> str:
    return FS1_RECORD.read_text(encoding="utf-8")


def _fs1_status_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip().lower().startswith("status:"):
            return line.strip()
    return ""


def _fs1_is_closed(text: str) -> bool:
    """CLOSED only when the record says so explicitly and is not PARTIAL."""
    status = _fs1_status_line(text)
    if not status:
        return False
    if re.search(r"\bPARTIAL\b|\bNOT closed\b|\bOPEN\b", status, re.I):
        return False
    return bool(FS1_CLOSED_RE.search(status))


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
    for line in netlist_text.splitlines():
        if any(k in line for k in ("(comp ", "(value ", "(footprint ", "(ref ")):
            if any(p.search(line) for p in CARRIER_PATTERNS):
                hits.append(line.strip())
    return hits


def test_fs1_record_exists_and_declares_a_status():
    text = _fs1_text()
    assert _fs1_status_line(text), (
        "FS1 record has no Status line; the gate cannot decide whether selection "
        "is closed, so it fails closed"
    )


def test_netlist_carries_no_carrier_connector_while_fs1_open():
    fs1 = _fs1_text()
    if _fs1_is_closed(fs1):
        pytest.skip("FS1 is recorded CLOSED; carrier connectors are permitted")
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


def test_gate_is_not_vacuous():
    """Positive control: the detector must actually match a connector component."""
    injected = (
        '(comp (ref "J_CARRIER_TEST") (value "M80-5101642")\n'
        '  (footprint "Connector_Harwin:Harwin_M80-510")'
    )
    assert _carrier_refs(injected), "carrier detector matched nothing; gate is vacuous"


def test_partial_status_is_not_treated_as_closed():
    """The specific regression that matters: PARTIAL must never read as CLOSED."""
    assert not _fs1_is_closed("Status: **FS1 PARTIAL — gate NOT closed.**")
    assert not _fs1_is_closed("Status: FS1 open")
    assert _fs1_is_closed("Status: FS1 — CLOSED (evidence linked)")
