#!/usr/bin/env python3
"""Claim provenance gate — refuse to let a stale or unowned fact into a record.

Two failure classes are checked, both measured in this repo:

1. **STALE TREE.** An audit was written from a checkout 1,953 commits behind
   `master` (2026-12-04) because a long-lived clone's `origin` fetch had failed
   silently. Every conclusion drawn was wrong. Any claim produced from a tree
   that is not the published tip is invalid, so this gate checks the tree the
   claim was made from.

2. **UNOWNED PARAMETER.** Two records asserting different values for the same
   physical parameter, with nothing surfacing the disagreement (four instances
   measured on 2026-10-07/08; the registry exists for this). A record that
   states a registered parameter must either match the canonical value or carry
   one of the annotation markers the registry defines.

Exit codes (fail-closed, same convention as scripts/param_ssot_check.py):
    0  pass
    1  a claim is invalid (stale tree, or unowned/conflicting parameter)
    2  cannot determine (missing registry, unreadable file, no git metadata)

Usage:
    python3 scripts/claim_provenance_check.py --tree
    python3 scripts/claim_provenance_check.py --claim docs/analysis/FOO.md
    python3 scripts/claim_provenance_check.py --claim FOO.md --json

The `--claim` form is what a worker runs before committing an audit or report.
`--tree` is cheap and belongs in the pre-commit hook and in CI.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The gate must inspect the tree it is RUN IN, not the tree it lives in — a stale
# clone can happily invoke a current copy of this script (measured 2026-12-05:
# running the worktree's copy from inside /data/repos/balloon-fresh reported
# "tree ok" because it resolved its own path). Resolve the git toplevel first and
# fall back to the script's own location only when git cannot answer.
def _tree_root() -> Path:
    try:
        p = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                           cwd=Path.cwd(), capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip():
            return Path(p.stdout.strip())
    except Exception:  # noqa: BLE001
        pass
    return ROOT


ROOT = _tree_root()
REGISTRY = ROOT / "docs" / "ssot" / "parameters.json"

PASS, INVALID, UNDETERMINED = 0, 1, 2

# Severity is NOT numeric order: INVALID (we know it is wrong) outranks
# UNDETERMINED (we could not tell). Using max() here silently reported a stale
# tree as "cannot determine", which is the weaker verdict — measured 2026-12-05.
_SEVERITY = {PASS: 0, UNDETERMINED: 1, INVALID: 2}


def worst(a: int, b: int) -> int:
    """Return the more severe of two exit codes."""
    return a if _SEVERITY[a] >= _SEVERITY[b] else b


def run(*args: str) -> tuple[int, str]:
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def tree_state() -> dict:
    """Where is this tree relative to the published tip?"""
    rc, out = run("git", "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0:
        raise RuntimeError(f"not a git tree: {out.strip()[:200]}")
    branch = out.strip()

    rc, head = run("git", "rev-parse", "HEAD")
    if rc != 0:
        raise RuntimeError(f"cannot resolve HEAD: {head.strip()[:200]}")

    # Prefer the remote-tracking ref; fall back to the local default branch.
    tip = None
    tip_name = None
    for ref in ("origin/master", "origin/main", "origin/HEAD"):
        rc, out = run("git", "rev-parse", "--verify", "--quiet", ref)
        if rc == 0 and out.strip():
            tip = out.strip()
            tip_name = ref
            break
    if tip is None:
        rc, out = run("git", "rev-parse", "--abbrev-ref", "origin/HEAD")
        if rc == 0 and out.strip():
            rc2, sha = run("git", "rev-parse", out.strip())
            if rc2 == 0:
                tip = sha.strip()

    behind = ahead = None
    if tip:
        rc, out = run("git", "rev-list", "--left-right", "--count", f"HEAD...{tip}")
        if rc == 0 and out.strip():
            parts = out.split()
            ahead, behind = int(parts[0]), int(parts[1])

    dirty = False
    rc, out = run("git", "status", "--porcelain")
    if rc == 0:
        # Ignore the gate's own run artefacts.
        dirty = any(
            line.strip() and ".hermes/" not in line
            for line in out.splitlines()
        )

    return {
        "branch": branch,
        "head": head.strip(),
        "tip_ref": tip,
        "tip_ref_name": tip_name,
        "ahead": ahead,
        "behind": behind,
        "dirty": dirty,
    }


def check_tree(state: dict, allow_dirty: bool) -> tuple[int, list[str]]:
    msgs: list[str] = []
    code = PASS

    if state["tip_ref"] is None:
        msgs.append("cannot determine the published tip (no origin/master, origin/main "
                    "or origin/HEAD) — refusing to certify this tree")
        return UNDETERMINED, msgs

    if state["behind"] is None:
        msgs.append("cannot determine how far behind the published tip this tree is")
        return UNDETERMINED, msgs

    if state["behind"] > 0:
        msgs.append(
            f"STALE TREE: HEAD is {state['behind']} commit(s) BEHIND the published tip. "
            f"Anything read from this tree is history, not the project. "
            f"Branch '{state['branch']}' @ {state['head'][:9]}. "
            f"Fix: git fetch origin, then work from a worktree pinned to origin/master.")
        code = INVALID

    # Staleness is reported first and is the more serious finding: a dirty tree
    # is unreproducible, a stale tree is simply WRONG. Do not let the cheaper
    # failure hide the expensive one (measured 2026-12-05: the stale checkout was
    # clean, and the gate reported only "dirty" on the good tree).
    if state["dirty"] and not allow_dirty:
        msgs.append("working tree has uncommitted changes — a claim made from it "
                    "cannot be reproduced by anyone else (pass --allow-dirty if you "
                    "are only checking the parameter registry)")
        code = worst(code, INVALID)

    if not msgs:
        msgs.append(f"tree ok: '{state['branch']}' @ {state['head'][:9]} is the "
                    f"published tip ({state['ahead']} ahead, 0 behind)")
        msgs.append(f"compared against local ref {state.get('tip_ref_name', 'origin/master')} "
                    f"@ {state['tip_ref'][:9]} — run `git fetch origin` first if you have "
                    f"not, because this gate cannot tell a stale local ref from a current one")
    return code, msgs


def load_registry() -> dict:
    if not REGISTRY.exists():
        raise RuntimeError(f"registry missing: {REGISTRY}")
    return json.loads(REGISTRY.read_text())


def _iter_params(registry: dict):
    """Yield (id, entry) for every registered parameter.

    The registry stores parameters as a LIST under `parameters`, each entry
    carrying `id`, `owner`, `canonical`, `anchors`, `exempt` and a LIST of
    `{id, regex, note}` forbids. The first implementation iterated the top level
    and read `forbid` as a regex string, so it matched nothing and reported
    "no un-owned parameter values found" for a file asserting a forbidden value
    (measured 2026-12-05: `22 x 22 mm` passed). Accept both shapes so the gate
    cannot go vacuous again if the schema moves.
    """
    container = registry.get("parameters", registry)
    items = container.items() if isinstance(container, dict) else (
        (e.get("id", f"param{i}"), e) for i, e in enumerate(container or [])
    )
    for name, entry in items:
        if str(name).startswith("_") or not isinstance(entry, dict):
            continue
        if entry.get("forbid"):
            yield str(name), entry


def _forbid_patterns(entry: dict) -> list[tuple[str, str, str]]:
    """Normalise a parameter's `forbid` into a list of (id, regex, note)."""
    raw = entry.get("forbid")
    out: list[tuple[str, str, str]] = []
    if isinstance(raw, str):
        out.append((entry.get("id", "forbid"), raw, ""))
    elif isinstance(raw, dict):
        raw = [raw]
    if isinstance(raw, list):
        for i, item in enumerate(raw):
            if isinstance(item, str):
                out.append((f"{entry.get('id', 'forbid')}-{i}", item, ""))
            elif isinstance(item, dict) and item.get("regex"):
                out.append((str(item.get("id", f"{entry.get('id', 'forbid')}-{i}")),
                            str(item["regex"]), str(item.get("note", ""))))
    return out


def _exempt_globs(entry: dict) -> list[str]:
    raw = entry.get("exempt") or []
    if isinstance(raw, dict):
        raw = [raw]
    return [str(e.get("glob")) for e in raw if isinstance(e, dict) and e.get("glob")]


def _is_annotated(line: str, markers: list[str]) -> bool:
    for mk in markers:
        try:
            if re.search(mk, line, re.I):
                return True
        except re.error:
            if mk.lower() in line.lower():
                return True
    return False


def check_claim(path: Path, registry: dict) -> tuple[int, list[str]]:
    """A claim file must not assert an un-owned parameter value.

    Annotation is decided PER LINE. A file-wide marker is deliberately NOT
    honoured: `file_markers` includes `CORRECTION`, `single source of truth` and
    `INHERITED`, so trusting it for the whole file would let any document opt out
    of the check by mentioning one of those words anywhere (measured 2026-12-05).
    A file is exempt only when a parameter's own `exempt` glob names it.
    """
    if not path.exists():
        return UNDETERMINED, [f"claim file not found: {path}"]
    try:
        text = path.read_text()
    except Exception as exc:  # noqa: BLE001
        return UNDETERMINED, [f"cannot read {path}: {exc}"]

    markers = registry.get("line_markers", [])
    if isinstance(markers, dict):
        markers = list(markers.keys())
    lines = text.splitlines()

    msgs: list[str] = []
    code = PASS
    checked = 0

    for name, entry in _iter_params(registry):
        checked += 1
        if any(path.match(g) for g in _exempt_globs(entry)) or any(
            path.name == Path(g).name for g in _exempt_globs(entry)
        ):
            continue

        for fid, pattern, note in _forbid_patterns(entry):
            try:
                rx = re.compile(pattern, re.M)
            except re.error as exc:
                msgs.append(f"[{name}/{fid}] registry regex is invalid ({exc}) — registry defect")
                code = worst(code, UNDETERMINED)
                continue
            for m in rx.finditer(text):
                line_no = text[: m.start()].count("\n") + 1
                line = lines[line_no - 1] if line_no <= len(lines) else ""
                if _is_annotated(line, markers):
                    continue
                msgs.append(
                    f"[{name}/{fid}] line {line_no} asserts a value the registry does not "
                    f"own: {line.strip()[:110]!r}. {note} Canonical: "
                    f"{str(entry.get('canonical', '?'))[:90]} (owner: {entry.get('owner', '?')}). "
                    f"Cite the owner or annotate the line as historical."
                )
                code = worst(code, INVALID)

    if checked == 0:
        # A gate that cannot check must not look green (AGENTS.md rule 20).
        return UNDETERMINED, [
            "registry contains no parameter with a `forbid` pattern — the claim gate "
            "would pass vacuously, so it refuses instead. Fix docs/ssot/parameters.json."]

    if not msgs:
        msgs.append(f"no un-owned parameter values found in {path.name} "
                    f"({checked} registered parameter(s) checked)")
    return code, msgs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", action="store_true", help="check the tree is the published tip")
    ap.add_argument("--claim", type=Path, help="check a claim/report file against the registry")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="do not fail on an uncommitted working tree")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not args.tree and not args.claim:
        ap.error("give --tree and/or --claim <file>")

    results = []
    code = PASS
    try:
        state = tree_state()
    except Exception as exc:  # noqa: BLE001
        results.append({"check": "tree", "code": UNDETERMINED, "messages": [str(exc)]})
        state = None
        code = UNDETERMINED

    if state is not None:
        c, m = check_tree(state, args.allow_dirty)
        results.append({"check": "tree", "code": c, "state": state, "messages": m})
        code = worst(code, c)

    if args.claim:
        try:
            registry = load_registry()
        except Exception as exc:  # noqa: BLE001
            results.append({"check": "registry", "code": UNDETERMINED, "messages": [str(exc)]})
            registry = None
            code = worst(code, UNDETERMINED)
        if registry is not None:
            c, m = check_claim(args.claim, registry)
            results.append({"check": "claim", "path": str(args.claim), "code": c, "messages": m})
            code = worst(code, c)

    if args.json:
        print(json.dumps({"exit": code, "results": results}, indent=2))
    else:
        labels = {PASS: "ok", INVALID: "INVALID", UNDETERMINED: "cannot determine"}
        for r in results:
            for m in r["messages"]:
                print(f"  {labels.get(r['code'], '?'):<16} [{r['check']}] {m}")
        print(f"VERDICT: {'PASS' if code == PASS else ('FAIL' if code == INVALID else 'CANNOT DETERMINE')} "
              f"(exit {code})")

    return code


if __name__ == "__main__":
    raise SystemExit(main())
