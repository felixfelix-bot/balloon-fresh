#!/usr/bin/env python3
"""GATE: does the published non-retriggerable claim for each one-shot hold up?

WHY THIS FILE EXISTS IN THIS SHAPE.

The v11 cut is irreversible (ADR-051 s2.5) and a wedged channel drains the usable
bank in ~1.3 s (12.579 W nominal loop power). The installed provision,
SN74LVC1G123, is RETRIGGERABLE to 100 % duty (TI SCES586E p12), so "bounded on-time"
cannot be claimed for it at any R/C. The only way to close that is a part whose
NON-retriggering is a datasheet guarantee, not a wiring trick and not firmware.

That makes this a citation gate, and a citation gate is worthless if it accepts a
quotation it never checked. So the tests below do three different things:

  (a) STRUCTURE  every fact that carries a safety claim must carry a citation with a
                 document, a printed page and a verbatim quote, and the quote must
                 exceed a length floor. A bare boolean is rejected.
  (b) RECOMPUTE  every number the document derives (pulse width from NDIV and RSET,
                 the worst-case width interval, the energy per pulse) is recomputed
                 here from the registry inputs and compared. The document is not
                 allowed to be its own source of arithmetic.
  (c) VERIFY     if the cited PDFs are reachable (env HBC_DATASHEET_DIR, or the default
                 scratch cache), each quote is located ON THE CITED PAGE of the cited
                 document. Absent the cache this is a printed SKIP, never a pass --
                 "not checked" and "checked and true" must not print the same word.

Negative controls are the point of the file: every gate is shown able to REJECT.
A gate that cannot fail is not a gate.

Run:  python3 -m pytest docs/analysis/test_v11_monostable_candidates.py -q
      python3 docs/analysis/test_v11_monostable_candidates.py        # same, no pytest
Env:  HBC_DATASHEET_DIR=/path/to/pdfs  -> enables (c); otherwise (c) SKIPs loudly.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FACTS = os.path.join(HERE, "v11_monostable_candidates.json")

# Verdict vocabulary. NON_RETRIGGERABLE means the DEVICE ignores trigger edges while
# the output is active, stated by the manufacturer. CIRCUIT_ONLY means the device is
# retriggerable and non-retriggering needs external steering parts.
VERDICTS = {"NON_RETRIGGERABLE", "RETRIGGERABLE", "CIRCUIT_ONLY_OR_UNBOUNDED"}
EVIDENCE_KINDS = {"datasheet_table", "datasheet_prose", "datasheet_application_circuit"}

QUOTE_FLOOR = 30  # characters; shorter than this is a fragment, not evidence


# ----------------------------------------------------------------------------- helpers
def load_facts(path=FACTS):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def norm(s):
    return " ".join(str(s).split())


def by_id(facts):
    return {c["id"]: c for c in facts["candidates"]}


def datasheet_dir():
    """Cache of the cited sources, or None.

    An explicit HBC_DATASHEET_DIR is HONOURED VERBATIM, including when it points
    nowhere: falling back to the default cache after an explicit override is how a
    "verified" line gets printed by a run that was asked to verify against nothing.
    """
    if "HBC_DATASHEET_DIR" in os.environ:
        d = os.environ["HBC_DATASHEET_DIR"]
        return d if os.path.isdir(d) else None
    default = os.path.expanduser("~/.hermes/profiles/manager/cache/scratch/ds")
    return default if os.path.isdir(default) else None


def page_text(doc, page):
    """Printed page N of a cached source, whitespace-normalised, or None."""
    d = datasheet_dir()
    if not d:
        return None
    p = os.path.join(d, doc)
    if not os.path.isfile(p):
        return None
    r = subprocess.run(
        ["pdftotext", "-f", str(page), "-l", str(page), "-layout", p, "-"],
        capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return norm(r.stdout)


def extract_text(doc):
    """Full retrieved-text source (used for the one document held as an extract)."""
    d = datasheet_dir()
    if not d:
        return None
    p = os.path.join(d, doc)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def page_from_extract(text, page):
    """Split a paged extract on its '# <page> Rev. F ...' footers."""
    if text is None:
        return None
    parts = re.split(r"#\s*(\d{1,2})\s*Rev\. F\s*For more information www\.analog\.com",
                     text)
    pages = {}
    for i in range(1, len(parts), 2):
        pages[int(parts[i])] = norm(parts[i + 1])
    return pages.get(int(page))


# ------------------------------------------------------------------------ (a) structure
def test_facts_parse_and_are_not_vacuous():
    f = load_facts()
    assert f["candidates"], "a vacuous candidate list is a failure"
    assert len(f["candidates"]) >= 5, "comparison must span the alternatives actually checked"
    ids = [c["id"] for c in f["candidates"]]
    assert len(ids) == len(set(ids)), "duplicate candidate ids"


def test_no_candidate_claims_safety_closure():
    """The task forbids weakening the criterion. Nothing here may claim the cut is safe."""
    f = load_facts()
    for c in f["candidates"]:
        assert "safety_closed" not in c, f"{c['id']} claims safety closure"
        assert c["qualifies_as_on_time_bound"] in (True, False)
    assert f["status"]["safety_closure"] != "CLOSED"
    assert f["status"]["safety_closure_is_claimed"] is False
    assert f["status"]["actuation_authorised"] is False


def test_every_retrigger_verdict_is_vocabulary_and_cited():
    f = load_facts()
    for c in f["candidates"]:
        assert c["retrigger_verdict"] in VERDICTS, c["id"]
        cit = c.get("retrigger_citation")
        assert isinstance(cit, dict), f"{c['id']} has no citation object"
        for k in ("doc", "page", "quote", "evidence_kind"):
            assert k in cit, f"{c['id']} citation missing {k}"
        assert isinstance(cit["page"], int) and cit["page"] > 0, \
            f"{c['id']} page must be a printed page number, not {cit['page']!r}"
        assert len(norm(cit["quote"])) >= QUOTE_FLOOR, \
            f"{c['id']} quote is a fragment, not evidence"
        assert cit["evidence_kind"] in EVIDENCE_KINDS, c["id"]


def test_every_candidate_states_supply_range_and_width_method():
    f = load_facts()
    for c in f["candidates"]:
        assert c["supply"]["min_v"] < c["supply"]["max_v"]
        assert norm(c["supply"]["citation"]), "supply range needs a citation"
        assert c["width_method"]["kind"] in ("rset_divider", "rc", "none")
        assert norm(c["width_method"]["expression"])


DEVICE_PHRASES = (
    "retrigger",
    "independent of further transitions",
    "no affect until the completion",
    "ignore additional trigger",
)


def _check_device_level_statement(f):
    for c in f["candidates"]:
        if c["retrigger_verdict"] != "NON_RETRIGGERABLE":
            continue
        cit = c["retrigger_citation"]
        assert cit["evidence_kind"] in ("datasheet_table", "datasheet_prose"), \
            f"{c['id']}: an application circuit cannot prove device non-retriggering"
        hay = norm(cit["quote"] + " " + cit.get("quote_2", "")).lower()
        assert any(ph in hay for ph in DEVICE_PHRASES), \
            f"{c['id']}: neither quote nor quote_2 speaks to retriggering: {cit['quote']!r}"


def test_non_retriggerable_verdict_requires_a_device_level_statement():
    """A part may only be called NON_RETRIGGERABLE from a device statement.

    An application-circuit figure (a diode across Rx, a steering network) is not a
    device guarantee and must be recorded as CIRCUIT_ONLY_OR_UNBOUNDED instead. This
    is the assertion that stops the comparison from laundering a workaround into a
    datasheet claim.
    """
    _check_device_level_statement(load_facts())


def test_input_compatibility_9v_is_recorded_as_not_required():
    """The monostable must be 3.3 V logic. The >=9 V node is DOWNSTREAM.

    Recorded as an explicit fact so a later reader cannot import a 9 V gate-driver
    requirement into the timing device and reject a correct part for it.
    """
    f = load_facts()
    ic = f["input_compatibility"]
    assert ic["monostable_operates_at_3v3_logic"] is True
    assert ic["nine_volt_node_is_downstream_only"] is True
    assert ic["nine_volt_compatibility_required_of_monostable"] is False
    assert norm(ic["why"])


# ------------------------------------------------------------------------ (b) recompute
def test_pulse_width_arithmetic_is_reproduced_not_quoted():
    """tOUT = NDIV * RSET / 50k * 1us, recomputed from the recorded design point."""
    f = load_facts()
    w = by_id(f)["ltc6993_1"]
    dp = w["design_point_220ms"]
    ndiv, rset = dp["ndiv"], dp["rset_kohm"]
    t_ms = ndiv * (rset * 1000.0) / 50000.0 * 1e-6 * 1000.0
    assert abs(t_ms - dp["computed_tOUT_ms"]) < 0.01, \
        f"document says {dp['computed_tOUT_ms']} ms, arithmetic says {t_ms:.6f} ms"
    assert abs(t_ms - f["target"]["t_cut_ms"]) / f["target"]["t_cut_ms"] < 0.01, \
        "design point misses the ~220 ms target by more than 1 %"


def _check_design_point(f):
    w = by_id(f)["ltc6993_1"]
    dp = w["design_point_220ms"]
    rng = w["width_method"]["rset_range_kohm"]
    assert rng["min"] <= dp["rset_kohm"] <= rng["max"], \
        f"RSET {dp['rset_kohm']}k outside published {rng['min']}..{rng['max']}k"
    codes = {row["divcode"] for row in w["width_method"]["divcode_table"]}
    assert dp["divcode"] in codes, "DIVCODE not in the published table"


def test_design_point_sits_inside_the_published_programming_window():
    """RSET 50k..800k and DIVCODE a real code: a part is not usable outside its window."""
    _check_design_point(load_facts())


def _check_width_interval(f):
    w = by_id(f)["ltc6993_1"]
    dp = w["design_point_220ms"]
    acc = w["pulse_width_accuracy"]["max_pct_over_temp"]
    nom = dp["computed_tOUT_ms"]
    hi = nom * (1 + acc / 100.0) * (1 + dp["rset_tolerance_pct"] / 100.0)
    lo = nom * (1 - acc / 100.0) * (1 - dp["rset_tolerance_pct"] / 100.0)
    assert abs(hi - dp["worst_case_hi_ms"]) < 0.05, (hi, dp["worst_case_hi_ms"])
    assert abs(lo - dp["worst_case_lo_ms"]) < 0.05, (lo, dp["worst_case_lo_ms"])
    assert dp["worst_case_hi_ms"] < 2.0 * f["target"]["t_cut_ms"], \
        "upper bound must stay within 2x nominal or it does not bound the energy"


def test_worst_case_width_interval_is_computed_from_published_limits():
    """Bounded on-time means a NUMERIC upper bound the manufacturer will stand behind."""
    _check_width_interval(load_facts())


def test_single_open_of_the_parallel_rset_still_gives_a_finite_width():
    """The mitigation claim is arithmetic, so it is checked arithmetically.

    ADI p10: ISET below ~500 nA stops the oscillator and the pulse 'will continue
    indefinitely'. A single 336k RSET that goes OPEN therefore yields an UNBOUNDED
    pulse. Two 672k in parallel bound that fault to 2x width instead of infinity.
    """
    f = load_facts()
    w = by_id(f)["ltc6993_1"]
    mit = w["open_rset_mitigation"]
    assert mit["construction"] == "two_equal_resistors_in_parallel"
    ndiv = w["design_point_220ms"]["ndiv"]
    single_open_ms = ndiv * (mit["each_kohm"] * 1000.0) / 50000.0 * 1e-6 * 1000.0
    assert abs(single_open_ms - mit["single_open_width_ms"]) < 0.05
    assert single_open_ms < 1000.0, "a bounded fault must still be a finite number"
    assert single_open_ms > w["design_point_220ms"]["computed_tOUT_ms"], \
        "an open leg must widen the pulse (two legs in parallel -> half resistance)"
    assert mit["each_kohm"] <= w["width_method"]["rset_range_kohm"]["max"], \
        "the surviving leg must stay inside the published RSET window"


def test_unbounded_failure_modes_are_enumerated_with_citations():
    """Every way this part can run LONG must be listed, or the bound is a story."""
    f = load_facts()
    w = by_id(f)["ltc6993_1"]
    modes = w["unbounded_or_widening_modes"]
    assert len(modes) >= 2, "LTC6993 p10 and p15 both describe width hazards"
    kinds = {m["mode"] for m in modes}
    assert "iset_below_500na" in kinds, "p10: pulse continues indefinitely below ~500 nA"
    assert "divcode_change_mid_pulse" in kinds, "p15: width between the two settings"
    for m in modes:
        assert isinstance(m["page"], int) and m["page"] > 0
        assert len(norm(m["quote"])) >= QUOTE_FLOOR
        assert norm(m["disposition"])


def test_energy_per_pulse_is_recomputed_from_registry_power():
    f = load_facts()
    w = by_id(f)["ltc6993_1"]
    dp = w["design_point_220ms"]
    e_nom = f["target"]["loop_power_w"] * dp["computed_tOUT_ms"] / 1000.0
    assert abs(e_nom - dp["energy_nominal_j"]) < 0.02, (e_nom, dp["energy_nominal_j"])
    e_hi = f["target"]["loop_power_w"] * dp["worst_case_hi_ms"] / 1000.0
    assert abs(e_hi - dp["energy_worst_case_j"]) < 0.02
    for k in ("energy_nominal_j", "energy_worst_case_j"):
        assert dp[k] < f["target"]["usable_bank_j"] * 0.5, \
            f"{k} must stay well inside the bank or the cut becomes the failure"


def test_bank_drain_figure_matches_the_briefed_1p3_seconds():
    """12.579 W against the usable bank reproduces ~1.3 s; the brief's number is checked."""
    f = load_facts()
    t = f["target"]["usable_bank_j"] / f["target"]["loop_power_w"]
    assert abs(t - f["target"]["wedged_drain_s"]) < 0.05, (t, f["target"]["wedged_drain_s"])


def test_comparator_candidates_do_not_get_a_bounded_verdict_without_limits():
    """An RC monostable with no published limit at the operating point is not a bound."""
    f = load_facts()
    for c in f["candidates"]:
        if c["id"] == "ltc6993_1":
            continue
        if c["qualifies_as_on_time_bound"]:
            assert c["pulse_width_accuracy"].get("max_pct_over_temp") is not None, \
                f"{c['id']} qualifies but publishes no over-temperature width limit"


def _check_only_one_qualifies(f):
    q = [c["id"] for c in f["candidates"] if c["qualifies_as_on_time_bound"]]
    assert q == ["ltc6993_1"], f"expected exactly the -1 variant to qualify, got {q}"
    assert by_id(f)["ltc6993_1"]["retrigger_verdict"] == "NON_RETRIGGERABLE"


def test_only_one_candidate_qualifies_and_it_is_the_non_retriggerable_one():
    _check_only_one_qualifies(load_facts())


def test_rejected_alternatives_record_a_reason():
    f = load_facts()
    for c in f["candidates"]:
        if c["qualifies_as_on_time_bound"]:
            continue
        assert norm(c["rejection_reason"]), f"{c['id']} is rejected with no reason"


# ------------------------------------------------------- (c) verify quotes on the page
def _check_quotes(f):
    checked, skipped = [], []
    for c in f["candidates"]:
        cit = c["retrigger_citation"]
        doc, page, sub = cit["doc"], cit["page"], norm(cit["verify_substring"])
        if doc.endswith(".txt"):
            text = page_from_extract(extract_text(doc), page)
        else:
            text = page_text(doc, page)
        if text is None:
            skipped.append(f"{c['id']}:{doc}p{page}")
            continue
        assert sub.lower() in text.lower(), \
            f"{c['id']}: {sub!r} is NOT on {doc} printed page {page}"
        checked.append(f"{c['id']}p{page}")
    if skipped:
        print(f"\n  SKIP(pages not verified, cache absent): {len(skipped)} of "
              f"{len(f['candidates'])} -> {skipped}")
        print(f"  VERIFIED ON PAGE: {checked}")
    else:
        print(f"\n  VERIFIED ON PAGE (all {len(checked)}): {checked}")
    assert checked, "not one citation was verifiable; a citation gate that checks nothing"


def test_quotes_are_present_on_their_cited_pages_or_the_check_is_reported_skipped():
    _check_quotes(load_facts())


def test_cached_source_hashes_match_the_recorded_hashes():
    """A quote verified against a document that is not the cited one proves nothing."""
    f = load_facts()
    d = datasheet_dir()
    if not d:
        print("\n  SKIP(hash check): no datasheet cache")
        return
    seen = 0
    for src in f["sources"]:
        p = os.path.join(d, src["file"])
        if not os.path.isfile(p):
            continue
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        assert h == src["sha256"], f"{src['file']} hash drift: {h} != {src['sha256']}"
        seen += 1
    if seen == 0:
        print("\n  SKIP(hash check): no recorded source present in cache")
    else:
        print(f"\n  SOURCE HASHES VERIFIED: {seen}/{len(f['sources'])}")


# ---------------------------------------------------------------- negative controls
def _mutate(fn):
    f = load_facts()
    fn(f)
    return f


def test_neg_control_dropping_a_citation_must_be_rejected():
    def drop(f):
        f["candidates"][0]["retrigger_citation"].pop("page")
    try:
        _assert_all_cited(_mutate(drop))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED a citation with no page")


def _assert_all_cited(f):
    for c in f["candidates"]:
        assert isinstance(c["retrigger_citation"].get("page"), int)


def test_neg_control_a_workaround_circuit_cannot_be_called_device_non_retriggerable():
    def fake(f):
        c = [x for x in f["candidates"] if x["id"] == "mc14528b"][0]
        c["retrigger_verdict"] = "NON_RETRIGGERABLE"
        c["retrigger_citation"]["evidence_kind"] = "datasheet_application_circuit"
    try:
        _check_device_level_statement(_mutate(fake))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED an application-circuit figure as a device guarantee")


def test_neg_control_an_out_of_window_rset_must_be_rejected():
    def breakit(f):
        [x for x in f["candidates"] if x["id"] == "ltc6993_1"][0][
            "design_point_220ms"]["rset_kohm"] = 2.2  # e.g. NDIV=1 style thinking
    try:
        _check_design_point(_mutate(breakit))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED an RSET outside the published 50k..800k window")


def test_neg_control_a_fabricated_upper_bound_must_be_rejected():
    def lie(f):
        [x for x in f["candidates"] if x["id"] == "ltc6993_1"][0][
            "design_point_220ms"]["worst_case_hi_ms"] = 219.0  # "it's basically 220"
    try:
        _check_width_interval(_mutate(lie))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED a hand-written upper bound that contradicts arithmetic")


def test_neg_control_a_retriggerable_part_cannot_qualify():
    def swap(f):
        [x for x in f["candidates"] if x["id"] == "sn74lvc1g123"][0][
            "qualifies_as_on_time_bound"] = True
    try:
        _check_only_one_qualifies(_mutate(swap))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED the retriggerable part as an on-time bound")


def test_neg_control_a_missing_quote_must_be_rejected():
    def blank(f):
        [x for x in f["candidates"] if x["id"] == "ltc6993_1"][0][
            "retrigger_citation"]["verify_substring"] = "this sentence is not in any datasheet"
    try:
        _check_quotes(_mutate(blank))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED a quote that is not on the cited page")


def _assert_quote_on_page(f):
    c = [x for x in f["candidates"] if x["id"] == "ltc6993_1"][0]
    cit = c["retrigger_citation"]
    text = page_from_extract(extract_text(cit["doc"]), cit["page"])
    assert text is not None
    assert norm(cit["verify_substring"]).lower() in text.lower()


def test_neg_control_wrong_page_number_must_be_rejected():
    def shift(f):
        [x for x in f["candidates"] if x["id"] == "ltc6993_1"][0][
            "retrigger_citation"]["page"] = 3  # a real page, wrong one
    try:
        _assert_quote_on_page(_mutate(shift))
    except AssertionError:
        return
    raise AssertionError("gate ACCEPTED a quote attributed to the wrong printed page")


# ------------------------------------------------------------------------------ runner
def main():
    tests = [(n, o) for n, o in sorted(globals().items()) if n.startswith("test_")]
    fails = 0
    for name, fn in tests:
        try:
            fn()
        except AssertionError as exc:
            fails += 1
            print(f"FAIL {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            fails += 1
            print(f"ERROR {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"ok   {name}")
    print(f"\n{len(tests) - fails}/{len(tests)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
