"""The cut path's own decision record must name a part that can do what it demands.

THE DEFECT THIS GUARDS (measured 2026-12-16 on `pr/flight-two-radio-source`, ADR-162
commit 90e1aa26): the ADR requires, in the same Decision block,

    item 1:  U_CUT<n> becomes SN74LVC1G123          (a RETRIGGERABLE monostable)
    item 3:  Re-trigger must be non-retriggerable   (for the cut path)

Those two cannot both be satisfied. TI SCES586E Rev E, Features:

    "Retriggerable for Very Long Output Pulses, Up to 100% Duty Cycle"

so the part selected in item 1 is the one property item 3 forbids. Implemented as
written, a firmware retry loop or a reset that re-pulses the trigger keeps the
nichrome energised at 100 % duty -- exactly the case the ADR exists to close.

WHY THIS IS A TEST AND NOT A PROSE NOTE. The repo's own rule (AGENTS.md): a review
finding that cannot fail a build gets ignored. This finding existed as two
adjacent bullet points in one document for three days and was not caught by
anything, including the 9-test suite that shipped beside it in the same commit,
because that suite asserts the DEFECT (a transparent latch) rather than checking
that the CHOSEN FIX can meet its own requirement.

It reads the ADR text, so the check tracks the record rather than a copy of it.
"""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
# Renumbered 162 -> 163 on 2026-12-16: 162 is held by 162-site-c-control-interface.md
# (ADR-162, Site C). tests/test_adr_number_allocation_across_refs.py guards that.
ADR = os.path.join(REPO, "docs", "adr", "163-cut-driver-bounds-its-own-pulse.md")

# Parts that IGNORE further trigger edges until the pulse ends. Adding a verified
# non-retriggerable part here is the intended way to clear this test.
NON_RETRIGGERABLE = {
    "LTC6993-1": "rising-edge trigger, ignores retrigger (AD LTC6993 Rev F, Table 2)",
    "LTC6993-3": "falling-edge trigger, ignores retrigger (AD LTC6993 Rev F, Table 2)",
    "74HC221": "non-retriggerable dual monostable (Nexperia 74HC221)",
    "CD74HC221": "non-retriggerable dual monostable (TI CD74HC221)",
    "MM74HC221A": "non-retriggerable dual monostable (Fairchild)",
}

# Parts that DO honour further triggers and therefore cannot satisfy item 3.
RETRIGGERABLE = {
    "SN74LVC1G123": "retriggerable, up to 100% duty (TI SCES586E Rev E)",
    "74LVC1G123": "retriggerable, up to 100% duty (TI SCES586E Rev E)",
    "LTC6993-2": "retriggerable (AD LTC6993 Rev F, Table 2)",
    "LTC6993-4": "retriggerable (AD LTC6993 Rev F, Table 2)",
}


def adr_text():
    if not os.path.exists(ADR):
        pytest.skip("the cut-driver ADR is not on this branch")
    return open(ADR, encoding="utf-8").read()


def decision_block(text):
    m = re.search(r"^## Decision$(.*?)^## ", text, re.M | re.S)
    assert m, "ADR-162 has no '## Decision' section -- the record's shape changed"
    return m.group(1)


def selection_text(block):
    """What the Decision COMMITS TO, with rationale-by-comparison removed.

    A good record has to be able to name the part it is withdrawing: the correction
    paragraph and the "Compare: <old part> ... which fails point 3" clause are what make
    the decision auditable, and deleting them to satisfy a regex would make the record
    worse. So this strips:

      * a paragraph beginning '**CORRECTION';
      * every sentence that mentions a retriggerable part, because in a corrected record
        such a sentence can only be explaining why that part was rejected.

    What survives is the part the ADR actually SELECTS, which is the thing that must be
    non-retriggerable. The assertion is then about the selection, not about vocabulary.

    (The first version of this helper only stripped the CORRECTION paragraph and failed
    on the corrected record, because item 1 also names the old part in a "Compare:"
    clause. The test was wrong, not the ADR. Recorded so it is not reintroduced.)
    """
    out = re.sub(r"^[ \t]*\*\*CORRECTION.*?(?=^\d+\.\s|^## |\Z)", "",
                 block, flags=re.M | re.S)
    sentences = re.split(r"(?<=[.;:])\s+", out)
    kept = [s for s in sentences
            if not any(p in s for p in RETRIGGERABLE)]
    return " ".join(kept)


def test_the_decision_both_selects_a_part_and_demands_non_retrigger():
    """Guard the premise: if either clause is gone, this test is measuring nothing."""
    d = decision_block(adr_text())
    assert re.search(r"non-retriggerable", d, re.I), (
        "the Decision no longer requires a non-retriggerable trigger; this test's "
        "premise is gone and it must be re-derived, not deleted")
    assert re.search(r"SN74LVC1G\d+|LTC6993|74HC221", d), (
        "the Decision no longer names a part; nothing to check")


def test_the_selected_part_is_capable_of_the_non_retrigger_requirement():
    """THE DEFECT: a retriggerable part cannot discharge a non-retriggerable duty."""
    d = selection_text(decision_block(adr_text()))
    named = {p for p in list(RETRIGGERABLE) + list(NON_RETRIGGERABLE)
             if re.search(r"\b%s\b" % re.escape(p), d)}
    assert named, "no known monostable part SELECTED in the Decision"
    bad = sorted(named & set(RETRIGGERABLE))
    assert not bad, (
        "ADR-162 requires a NON-retriggerable trigger (Decision item 3) but selects "
        "%s, which is retriggerable: %s.\n"
        "A firmware retry or reset re-pulse would hold the cutter at 100%% duty -- the "
        "exact failure the ADR closes.\n"
        "Verified non-retriggerable alternatives: %s"
        % (", ".join(bad),
           "; ".join("%s = %s" % (b, RETRIGGERABLE[b]) for b in bad),
           "; ".join("%s = %s" % (k, v) for k, v in sorted(NON_RETRIGGERABLE.items()))))


def test_no_part_SELECTED_in_the_cut_decision_is_retriggerable():
    """Stricter companion: no retriggerable part may be the chosen one.

    Naming one in a correction is allowed and required for auditability; SELECTING
    one is the defect.
    """
    d = selection_text(decision_block(adr_text()))
    bad = sorted(p for p in RETRIGGERABLE if re.search(r"\b%s\b" % re.escape(p), d))
    assert not bad, (
        "retriggerable part(s) still selected in the cut Decision: %s "
        "(a correction paragraph naming a withdrawn part is exempt)" % bad)


def test_the_suite_beside_the_adr_does_not_hardcode_the_retriggerable_part():
    """The 9 tests that shipped with 90e1aa26 must not pin the part this test rejects.

    If they do, fixing the ADR makes them red and the next person reverts the fix.
    """
    t = os.path.join(REPO, "tracker", "hardware", "test_cut_pulse_is_bounded.py")
    if not os.path.exists(t):
        pytest.skip("the ADR's companion suite is not on this branch")
    src = open(t, encoding="utf-8").read()
    bad = sorted(p for p in RETRIGGERABLE if p in src)
    assert not bad, (
        "test_cut_pulse_is_bounded.py hardcodes %s; fixing ADR-162 to a "
        "non-retriggerable part would break it, so both must move together" % bad)
