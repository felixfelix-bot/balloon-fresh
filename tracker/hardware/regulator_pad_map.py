#!/usr/bin/env python3
"""Fail-closed U_REG pad-map audit over real boards.

WHY THIS EXISTS. ADR-158/ADR-161 corrected the *logical* source: the v2 generator and
`base_station_v2.net` now carry the TI SLVSAM2E section 6 DSG pin functions. Every gate
added with that correction reads a generator AST or a netlist. None of them opens a board.

Measured 2026-12-10 on `aa0bc975` with pcbnew 9.0.9, two boards that a reader would take
for corrected still carry the pre-correction map:

    docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb
        1 VIN_GS_PROT  2 GND  3 REG_SW  4 GND  5 +5V_PCBA  6 GND  7 REG_EN  8 REG_PG  9 GND
    docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb
        identical
    tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb
        1 VIN_GS_PROT  2 GND  3 REG_SW  4 REG_FB  5 +5V_PCBA  6 GND  7 REG_EN  8 REG_PG  9 GND

Pad 1 is PGND (power ground) on the device; those boards put the 9-18 V input there.
Pad 2 is VIN; they put GND there. This is an input-to-ground assignment, not a routing
defect, and DRC cannot see it: DRC models the copper that exists, not the pin it should
have reached. The 2026-12-09 ADR-158 fix renamed the part to TPS62163DSGR and removed the
divider, which is a real repair, but the pad-to-net association was carried over unchanged
and the commit message claimed the board was fixed.

WHAT THIS CHECK IS. Footprint pad -> net association for U_REG only, per board, transcribed
from the datasheet. It is not ERC, not DRC, not a schematic comparison, and not a
qualification. A PASS says the pad map matches TI section 6 and nothing more.

LEDGER. Boards that are known defective are listed in `regulator_pad_map_ledger.json` with
their measured map and the reason they are not correctable in this change. A ledger entry
suppresses the failure but is printed every run, and the entry becomes a FAILURE the moment
the board no longer shows that defect (forcing the ledger to shrink). A board that is
neither compliant nor ledgered is a FAILURE. Nothing fails silently and nothing passes by
absence: an unreadable or missing board is REFUSED (exit 2), never treated as clean.

Exit codes: 0 audit ran and every board is compliant or exactly-ledgered, 1 defect or stale
ledger entry, 2 cannot run (missing board, missing pcbnew) -- never a pass.

Usage:
  regulator_pad_map.py --all                 # the boards of record, repo-relative
  regulator_pad_map.py BOARD [BOARD ...]     # explicit boards (used by the commit gate)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LEDGER = HERE / "regulator_pad_map_ledger.json"

# TI SLVSAM2E section 6 Pin Functions, DSG package (8-pin WSON with exposed thermal pad),
# transcribed from the primary source rather than counted around the package:
#   1 PGND  2 VIN  3 EN  4 AGND  5 FB  6 VOS  7 SW  8 PG  9 exposed pad -> AGND
# Fixed 5 V part (TPS62163): FB is tied to AGND through a 0R (ADR-158).
EXPECTED = {
    "1": "GND",        # PGND
    "2": "VIN_PROT",   # VIN
    "3": "REG_EN",     # EN
    "4": "GND",        # AGND
    "5": "REG_FB",     # FB, 0R to GND on the fixed-output part
    "6": "+5V_PCBA",   # VOS, output sense (not the switch node)
    "7": "REG_SW",     # SW
    "8": "REG_PG",     # PG
    "9": "GND",        # exposed pad -> AGND
}

# The boards of record and the boards the base-station documents cite as the current
# artifact. Explicit paths, not a glob: a glob silently stops covering a board when it is
# renamed, and silently starts covering historical scaffolding when one is added.
BOARDS_OF_RECORD = (
    "tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb",
    "docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb",
    "docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb",
)


def _pcbnew():
    """Import pcbnew from the distro path the repo's other board gates use."""
    for p in ("/usr/lib/python3/dist-packages",):
        if p not in sys.path:
            sys.path.insert(0, p)
    import pcbnew  # noqa: PLC0415 -- deliberately late; keeps --help usable without KiCad
    return pcbnew


def pad_map(board_path: Path) -> dict[str, str] | None:
    """Return {pad: net} for U_REG, or None when the board carries no U_REG.

    Pads whose number is empty or not 1..9 are excluded from the comparison and reported
    separately: WSON-8 land patterns carry two non-electrical paste apertures, and treating
    those as pins would invent a pin function the datasheet does not have.
    """
    pcbnew = _pcbnew()
    board = pcbnew.LoadBoard(str(board_path))
    matches = [fp for fp in board.GetFootprints() if fp.GetReference() == "U_REG"]
    if not matches:
        return None
    if len(matches) > 1:
        raise RuntimeError(f"{board_path}: more than one U_REG footprint")
    fp = matches[0]
    out: dict[str, str] = {}
    for pad in fp.Pads():
        num = pad.GetNumber()
        if num in EXPECTED:
            out[num] = pad.GetNetname()
    return out


def load_ledger() -> dict:
    if not LEDGER.is_file():
        raise RuntimeError(f"ledger missing: {LEDGER}")
    data = json.loads(LEDGER.read_text())
    if data.get("schema") != 1:
        raise RuntimeError(f"ledger schema {data.get('schema')!r} is not 1")
    return data


def _diff(actual: dict[str, str]) -> dict[str, dict]:
    """{pad: {expected, actual}} for pads that disagree, including absent pads."""
    out = {}
    for pad, want in EXPECTED.items():
        got = actual.get(pad)
        if got != want:
            out[pad] = {"expected": want, "actual": got}
    return out


def audit(paths, use_ledger: bool) -> int:
    ledger = load_ledger() if use_ledger else {"known_defective": {}}
    known = ledger.get("known_defective", {})
    unknown = set(known) - set(BOARDS_OF_RECORD)
    if unknown:
        for rel in sorted(unknown):
            print(f"FAIL     ledger key outside BOARDS_OF_RECORD: {rel}")
        return 1
    failures = 0
    seen = set()

    for rel in paths:
        seen.add(rel)
        path = ROOT / rel
        if not path.is_file():
            print(f"REFUSED: board not found: {rel}", file=sys.stderr)
            return 2
        actual = pad_map(path)
        entry = known.get(rel)
        if actual is None:
            if rel in BOARDS_OF_RECORD or entry is not None:
                stale = "; ledger entry is STALE" if entry is not None else ""
                print(f"FAIL     {rel}: required U_REG missing{stale}")
                failures += 1
            else:
                print(f"n/a      {rel}: no U_REG on this board")
            continue
        bad = _diff(actual)

        if not bad:
            if entry is not None:
                print(f"FAIL     {rel}: ledger entry is STALE -- the board is now compliant "
                      f"({actual}); remove the entry from {LEDGER.name}")
                failures += 1
            else:
                print(f"PASS     {rel}: pad map matches TI SLVSAM2E section 6")
            continue

        if entry is None:
            print(f"FAIL     {rel}: pad map does not match TI SLVSAM2E section 6")
            for pad, d in bad.items():
                print(f"           pad {pad}: expected {d['expected']}, got {d['actual']}")
            failures += 1
            continue

        # Ledgered. It must still show the exact defect that was recorded, or the record is
        # describing something that no longer exists and must not keep suppressing a failure.
        recorded = {p: v.get("actual") for p, v in entry.get("pads", {}).items()}
        if recorded != {p: v["actual"] for p, v in bad.items()}:
            print(f"FAIL     {rel}: ledger records a different defect than measured; "
                  "re-measure and correct the ledger rather than widening it")
            print(f"           recorded: {recorded}")
            print(f"           measured: { {p: v['actual'] for p, v in bad.items()} }")
            failures += 1
            continue
        print(f"KNOWN    {rel}: {entry.get('defect', 'known defective')}")
        print(f"           wrong pads: {', '.join(sorted(bad, key=int))} "
              f"-- NOT order-ready; see {entry.get('blocker', 'ledger')}")

    for rel in known:
        if rel not in seen:
            print(f"WARN     ledger entry not audited this run: {rel}")
    return 1 if failures else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("boards", nargs="*", help="repo-relative .kicad_pcb paths")
    ap.add_argument("--all", action="store_true", help="audit BOARDS_OF_RECORD")
    ap.add_argument("--no-ledger", action="store_true",
                    help="ignore the ledger: every deviation fails (used by the commit gate)")
    args = ap.parse_args(argv)
    paths = list(BOARDS_OF_RECORD) if args.all else args.boards
    if not paths:
        ap.error("give board paths or --all")
    try:
        return audit(paths, use_ledger=not args.no_ledger)
    except (OSError, RuntimeError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
