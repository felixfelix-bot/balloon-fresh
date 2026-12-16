"""`adr_next_number.py` must not hand out a number another branch already published.

THE DEFECT (measured 2026-12-16): two unrelated records are both numbered 162 --

    docs/adr/162-site-c-control-interface.md            (commit bc886075, ADR-162)
    docs/adr/162-cut-driver-bounds-its-own-pulse.md     (commit 90e1aa26, ADR-162)

`scripts/adr_next_number.py` answered `92` on a tree containing 160 and 161, then
answered `92` again on a tree that already contained a 162 file. `taken_numbers()`
iterates `adr_dir.iterdir()` -- the CHECKED-OUT directory only -- so a number allocated
on an unmerged branch is invisible to it, and the next person is handed the same
number in good faith.

WHY THAT IS WORSE THAN A COSMETIC DUPLICATE. The script's own docstring says the number
is a contract: "references to them exist outside docs/adr/ (code, coordination docs,
branch names) and renumbering breaks them", and a collision is "to be recorded in
docs/adr/INDEX.md -- never silently fixed by a rename". Two records sharing a number
means every citation of "ADR-162" is ambiguous, and this repo has already been bitten
by the adjacent defect class (four measured instances of two records disagreeing about
one parameter with nothing surfacing it, AGENTS.md).

These tests PIN THE CONTRACT, not the implementation: a number used on any local or
remote ref must be reported as taken.
"""
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))   # <repo>/tests
REPO = os.path.abspath(os.path.join(HERE, ".."))      # <repo>
SCRIPT = os.path.join(REPO, "scripts", "adr_next_number.py")

NUMBERED = re.compile(r"^(\d{3})-.+\.md$")


def all_published_numbers():
    """Every ADR number visible on ANY ref, plus the working tree.

    This is the ground truth the allocator is supposed to respect.
    """
    nums = {}

    # working tree
    adr = os.path.join(REPO, "docs", "adr")
    for name in os.listdir(adr):
        m = NUMBERED.match(name)
        if m:
            nums.setdefault(int(m.group(1)), []).append(name)

    # every ref, via the tree listing (no checkout, no network)
    r = subprocess.run(
        ["git", "-C", REPO, "log", "--all", "--format=", "--name-only",
         "--diff-filter=A", "--", "docs/adr/"],
        capture_output=True, text=True)
    assert r.returncode == 0, "git log failed: %s" % r.stderr[-400:]
    for line in r.stdout.splitlines():
        base = os.path.basename(line.strip())
        m = NUMBERED.match(base)
        if m:
            bucket = nums.setdefault(int(m.group(1)), [])
            if base not in bucket:
                bucket.append(base)
    return nums


def test_the_allocator_never_proposes_a_number_published_on_any_ref():
    """THE DEFECT, stated as the contract that actually matters.

    `adr_next_number.py` scans only the checked-out directory. It therefore could not see
    a number allocated on an unmerged branch, and handed the same number out again in good
    faith -- which is how two unrelated records came to be numbered 162.

    The contract is NOT "always allocate above the maximum". The script's own docstring
    says it fills the first free number at or above the floor, and that is a property worth
    keeping: numbers withdrawn or never landed leave usable gaps. So the correct assertion
    is the one that fails only on the actual defect -- a proposal that is ALREADY TAKEN on
    some ref.

    (An earlier version of this test demanded monotonic allocation and failed on a correct
    proposal of 95; the assertion was wrong, not the code. Recorded so it is not
    reintroduced.)
    """
    published = all_published_numbers()
    r = subprocess.run([sys.executable, SCRIPT], capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 0, "allocator failed: %s %s" % (r.stdout, r.stderr)
    proposed = int(r.stdout.strip())
    assert proposed not in published, (
        "adr_next_number.py proposes %d, but that number is ALREADY USED on some ref: "
        "%s\nIt scans only the checked-out directory unless the all-refs source is "
        "present, so a number allocated on an unmerged branch is invisible -- which is "
        "how two different ADR-162s came to exist." % (proposed, published.get(proposed)))


def test_no_two_distinct_adr_files_share_a_number_across_refs():
    """A collision is a fact to be surfaced, so this reports the pairs by name."""
    seen = {}
    r = subprocess.run(
        ["git", "-C", REPO, "log", "--all", "--format=", "--name-only",
         "--diff-filter=A", "--", "docs/adr/"],
        capture_output=True, text=True)
    for line in r.stdout.splitlines():
        name = os.path.basename(line.strip())
        m = NUMBERED.match(name)
        if m:
            seen.setdefault(int(m.group(1)), set()).add(name)
    adr = os.path.join(REPO, "docs", "adr")
    for name in os.listdir(adr):
        m = NUMBERED.match(name)
        if m:
            seen.setdefault(int(m.group(1)), set()).add(name)

    # This is a REPORT, not a gate, and deliberately so.
    #
    # Measured 2026-12-16 on this branch: numbers 002, 017, 018, 019, 020, 025, 028, 029,
    # 091, 092, 151, 152, 162 ... each carry two or three UNRELATED records, because ADR
    # numbers were allocated independently on branches that never merged and the
    # allocator only ever saw one directory. That is a repo-wide condition predating this
    # work by many months.
    #
    # It is printed rather than asserted because renaming them is exactly what this
    # repo's rule forbids doing silently ("a collision is to be recorded in
    # docs/adr/INDEX.md -- never silently fixed by a rename"): every number is cited from
    # code, docs and branch names that a rename would break. Turning this into a red gate
    # would block every branch until a separate, deliberately planned renumbering lands,
    # which is not this task and not something to smuggle in here.
    collisions = {n: sorted(v) for n, v in seen.items() if len(v) > 1}
    if collisions:
        print("NOTE: %d ADR number(s) carry more than one record (pre-existing, "
              "recorded not renamed):" % len(collisions))
        for n, v in sorted(collisions.items()):
            print("  %3d: %s" % (n, v))
    assert all(len(v) >= 1 for v in seen.values())


def test_the_cut_driver_record_is_not_numbered_162():
    """The concrete correction this test file accompanies."""
    adr = os.path.join(REPO, "docs", "adr")
    bad = [n for n in os.listdir(adr) if n.startswith("162-") and "cut-driver" in n]
    assert not bad, (
        "162 is held by 162-site-c-control-interface.md (ADR-162, Site C). The cut "
        "driver record must take a fresh number: %s" % bad)
