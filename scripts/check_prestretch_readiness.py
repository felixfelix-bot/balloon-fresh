#!/usr/bin/env python3
"""Validate the explicit pre-stretch status contract, never grant arm permission.

Exit 0 means an honest not-ready declaration, NOT release approval. --require-ready
is the release invocation and fails until a separately reviewed qualification
contract exists. Structural presence alone cannot satisfy that contract.
"""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from check_prestretch_actuator_presence import inspect

STATUS = "docs/prestretch/actuation-status.json"
NET = "tracker/hardware/pressure-controller-core/core.xml"


def check(root, require_ready=False):
    status = json.loads((root / STATUS).read_text())
    if (not isinstance(status, dict) or set(status) != {
            "schema_version", "actuation_status", "safe_to_arm"}
            or type(status["schema_version"]) is not int or status["schema_version"] != 1
            or status["actuation_status"] not in ("not_ready", "ready")
            or status["safe_to_arm"] is not False):
        raise ValueError("invalid status contract; safe_to_arm must be false")
    result = inspect(root / NET)  # Missing/malformed artifact refuses even not-ready.
    print(json.dumps(result, indent=2))
    if require_ready or status["actuation_status"] == "ready":
        if result["defects"]:
            print("prestretch: BLOCKED -- ready claim lacks required actuator structure")
        else:
            print("prestretch: BLOCKED -- presence only; qualification contract not implemented")
        return 1
    print("prestretch: NOT_READY -- declaration consistent; no release or arm permission")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    try:
        return check(args.root, args.require_ready)
    except (OSError, ValueError, TypeError, ET.ParseError) as exc:
        print(f"prestretch: REFUSED -- {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
