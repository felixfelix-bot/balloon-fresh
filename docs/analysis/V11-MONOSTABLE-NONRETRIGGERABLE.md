> **STATUS: CANDIDATE SELECTION — NOT A DESIGN RECORD.** Analysis only. No schematic, PCB, BOM or
> footprint change; no purchase; no actuation authority. Nothing here is bench-measured or
> temperature-qualified. `safety_closure` remains **OPEN**.

# v11 cut on-time: a datasheet-backed NON-retriggerable one-shot

| Provenance | Value |
|---|---|
| Date | 2026-12-16 |
| Branch / worktree | `pr/v11-mono-nonretrig` / `~/worktrees/v11-mono-nonretrig` |
| Base | `origin/master` @ `839129f0` (HEAD == origin/master, 0 behind at start) |
| Supersedes the blocker in | `9ce35870` (`pr/v11-cut-timing-analysis`) D4; `docs/fab/V11-CUT-CHANNELS.md` "Not proven" item 5 |
| Facts record | `docs/analysis/v11_monostable_candidates.json` |
| Tests | `docs/analysis/test_v11_monostable_candidates.py` — 25/25 pass |
| Exclusions | No board, BOM, schematic, generator or registry edit. No purchase. No measurement claimed. |

## 0. Answer first

**The requirement is met by one part, on one criterion. It is not met as a design.**

1. **YES — a hardware-bounded pulse width, from the LTC6993-1 alone.** Non-retriggering is a
   *device-level* manufacturer statement, not a wiring trick and not firmware: Table 2 on printed
   page 14 assigns `RETRIGGER = No` to the `-1`, and p14 states "Subsequent rising edges on TRIG
   have no affect until the completion of the one shot". p10 repeats it for the pin: "The
   LTC6993-1/LTC6993-3 will ignore additional trigger inputs until the output pulse has
   terminated."
2. **The bound is numeric and published, for the first time in this thread.** `NDIV = 32768`
   (DIVCODE 5), `RSET = 336 kΩ` gives **220.201 ms** nominal, and **212.53 – 227.94 ms** using TI-ADI's
   own ±3.0 % over-temperature width accuracy and a ±0.5 % resistor. That is 2.67–2.87 J against a
   16.35 J usable bank. Compare `9ce35870` D3, which could only offer a *conditional* screen of
   164.95–283.89 ms with `K` unverified.
3. **NO — the cut is not safe, and this document does not say it is.** Three width hazards survive
   on the same part (§5), and one of them — a DIVCODE-6 misprogramming — produces a **1761.6 ms,
   22.2 J** pulse that exceeds the entire usable bank. The part bounds retriggering. It does not
   bound its own configuration, its own RSET integrity, or the number of trigger edges.
4. **The obvious cheaper part fails on a different criterion, not on retriggering.**
   `SN74LV221A` is genuinely non-retriggerable (p10) and costs a fraction of the LTC6993-1, but at
   220 ms it sits ~220× outside its characterised capacitance with **no published maximum Rext** —
   the same extrapolation defect that stopped `9ce35870` from being a design (§3).
5. **Nothing was assumed from memory.** Six datasheets were fetched, hashed, and every
   safety-relevant quote is re-located **on its cited printed page** by the test file. Two parts
   could not be fetched at all and are recorded as UNVERIFIED rather than characterised (§7).

## 1. What "bounded on-time" has to mean here, and why the installed part cannot give it

The cut is irreversible (ADR-051 §2.5). The nominal loop is 12.579 W, so a channel that stays
conducting drains the usable 16.35 J bank in **~1.3 s** — the brief's figure, reproduced
arithmetically by `test_bank_drain_figure_matches_the_briefed_1p3_seconds`.

`SN74LVC1G123` is the installed provision. TI states on p12: *"It can support up to 100% duty cycle
from retriggering."* Every R/C choice therefore leaves the aggregate on-time unbounded under a
toggling or reset-looping source. There is no resistor value that fixes this. **Displacement is the
only route**, which is why this task searched for a different part rather than a different R/C.

### The criterion, stated so it cannot be quietly weakened

A candidate must, **from hardware alone, with no firmware dependency and no reliance on MCU state**:

| # | Requirement | Why it is the requirement |
|---|---|---|
| R1 | Device-level NON-retrigger guarantee, manufacturer-stated | A circuit workaround is not a bound; the retriggerable variants of this same family exist precisely because the difference is silicon |
| R2 | Trigger held high → **one** pulse, then stop | The recorded fault is a hung MCU holding `/CUT_FIRE`; the `-1` variant's Table 2 `No` is exactly this |
| R3 | A **published numeric** width limit at the ~220 ms operating point | An uncharacterised R/C pair is an extrapolation, and `9ce35870` proved an extrapolation cannot be a bound |
| R4 | Width settable to 220 ms **inside** the published programming window | A part whose divider cannot reach 220 ms cannot be the answer (§2.1) |
| R5 | 3.3 V logic operation | The monostable sees only the 3.3 V `/CUT_FIRE` domain |
| R6 | Width independent of supply droop over the pulse | The bank sags during the cut |

**What the requirement does NOT include, and must not be confused with it:** compatibility with the
≥9 V `/VSCAP` fault node. That node exists downstream of the timing device — it is what the cut-sense
divider protects the ADS1115 from (`V11-CUT-CHANNELS.md`, "Measured electrical result"). The
monostable never sees it. A 9 V input requirement would reject every correct 3.3 V part here; the
facts record carries this explicitly as `input_compatibility.nine_volt_node_is_downstream_only`.

## 2. The selected candidate: LTC6993-1

Source: **LTC6993-1/LTC6993-2, LTC6993-3/LTC6993-4, Rev. F**, 28 pages, SHA256
`c49df847…416e`. Fetched as a paged text extract: the PDF endpoint returned HTTP/2
`INTERNAL_ERROR` then repeated timeouts from this host. Page numbers below are the document's own
printed footers, 1–28.

### 2.1 The programming window is the trap

`tOUT = NDIV · RSET / 50 kΩ · 1 µs`, `RSET ∈ [50 k, 800 k]` (p1, p4, p12). Eight divider settings
(p13 Table 1). Solving 220 ms for every code:

| NDIV | DIVCODE | RSET for 220 ms | in window? |
|---|---|---|---|
| 1 | 0 | 11 000 kΩ | no |
| 8 | 1 | 1 375 kΩ | no |
| 64 | 2 | 171.9 kΩ | no |
| 512 | 3 | 21.48 kΩ | no |
| 4096 | 4 | 2685 kΩ | no |
| **32768** | **5** | **335.69 kΩ** | **yes** |
| 262144 | 6 | 41.96 kΩ | no |
| 2097152 | 7 | 5.25 kΩ | no |

**Exactly one of eight codes reaches 220 ms.** Note the counter-intuitive consequence on p13: the
code that *looks* like the accurate long-pulse choice, DIVCODE 6 (`262.1 ms to 4.194 s`), **cannot
produce 220 ms at all** — its minimum at `RSET = 800 k` is already 262.1 ms. A designer reaching for
the "220 ms class" code lands on a pulse 20 % too long at best and 8× too long if the RSET is not
re-derived (§5.3).

### 2.2 Design point and the bound

| Quantity | Value | Basis |
|---|---|---|
| DIVCODE / NDIV | 5 / 32768 | p13 Table 1 |
| DIV divider | R1 = 1000 k, R2 = 523 k → VDIV/V+ = 0.34375 | p13 Table 1, 1 % values |
| RSET | **336 kΩ, ±0.5 %** (two 672 k in parallel, §5.2) | E96; inside 50–800 k |
| Nominal tOUT | **220.201 ms** | recomputed by `test_pulse_width_arithmetic_is_reproduced_not_quoted` |
| Width accuracy | **±3.0 %** over full temperature, NDIV ≥ 512 | p4 Electrical Characteristics |
| Drift | ±0.006 %/°C, NDIV ≥ 512 | p4 |
| Supply sensitivity | −0.6 / −0.2 % over 4.5–5.5 V, NDIV ≥ 512 | p4 — bounded inside the ±3 % figure |
| **Worst case** | **212.53 – 227.94 ms** | extremes multiplied, not RSS |
| Energy | 2.770 J nominal, **2.867 J** worst case | 12.579 W × width |
| Start-up | 3.36 ms typ, OUT held LOW, TRIG ignored | p15, `tSTART = 500 · tMASTER` |
| DIVCODE settle | 1.29 ms worst case | p15, `16·(ΔDIVCODE+6)·tMASTER` |

The start-up behaviour is worth stating plainly because it is the **fail-safe direction**: p15 says
OUT is held low and TRIG is ignored during `tSTART` (Figure 6). The part cannot fire on power-up.
This is a property the installed LTC1G373 latch does *not* have — `v11_cut_channels.json` records
that it "guarantees NO power-up state".

Supply 2.25–5.5 V (p4); 3.3 V is comfortably in range, and TRIG thresholds track V+ (p5 Note 6), so
no level translation is needed. Temperature: choose the H (−40/125 °C) or MP (−55/125 °C) grade
(p2 Note 3); the C grade is 0–70 °C and is not a flight part.

## 3. Why the alternatives did not qualify

| Candidate | Non-retriggerable? | Cited | Supply | Width method | Verdict |
|---|---|---|---|---|---|
| **LTC6993-1** | **YES**, device table | p14 Table 2; p10 pin fn | 2.25–5.5 V | RSET + NDIV, **no timing cap** | **QUALIFIES** (R1–R6) |
| SN74LVC1G123 | **NO**, 100 % duty | p12 | 1.65–5.5 V | R/C, K·RC | rejected: R1, R3 |
| SN74LV221A | **YES**, device prose | p10 Overview | 2.0–5.5 V | R/C, 3 tabulated points only | rejected: **R3** |
| MC14528B | device is retriggerable; Fig. 8 is a *circuit* | p1, p7 | 3.0–18 V | `0.2·RX·CX·ln(VDD−VSS)` | rejected: R1, R3, R5 |
| TLC555 | **NO** — held-low trigger extends, RESET+TRIG reinitiates | p14, p17 | 2–15 V (C grade only at 3.3 V) | `1.1·RA·C` | rejected: R1, R5 |
| SN74LVC1G74 (interlock) | not a timer | p11 | 1.65–5.5 V | none | rejected: no time base |

Notes that matter more than the table:

- **SN74LV221A is the interesting rejection.** Its p10 statement — *"Once triggered, the outputs are
  independent of further transitions of the A and B inputs"* — is as strong as the LTC6993-1's, and
  p10 adds that it can substitute for the 'AHC123A "for those devices not using the retrigger
  feature". Its p5 table publishes `Rext ≥ 1 kΩ` with **no maximum** and `Cext: No restriction`, and
  its only tabulated widths are 2 k/28 pF, 10 k/0.01 µF and 10 k/0.1 µF (p7). A 220 ms point needs
  ~22 µF at 10 k, or ~2.2 MΩ at 0.1 µF: **220× past the largest characterised capacitance, and past
  any published maximum resistance.** Multiplying the ±10 % of the 1 ms point out to 22 µF is the
  exact extrapolation `9ce35870` D2 refused to make. Its 85 °C ceiling is a second, independent
  problem. *If a future revision needs the cheap part, the missing evidence is a vendor-guaranteed
  width limit at the chosen R/C — not a different resistor value.*
- **MC14528B is the trap worth naming.** Its own p1 description calls the *device* "retriggerable";
  the non-retriggerable behaviour is **Figure 8 on p7, an application circuit**. Recording it as
  `CIRCUIT_ONLY_OR_UNBOUNDED` is deliberate: this is exactly the workaround-as-guarantee laundering
  the test file refuses (`test_non_retriggerable_verdict_requires_a_device_level_statement`, with a
  negative control that plants the fake verdict and requires rejection). Its published width spec is
  a *between-circuit match* (25 % max), not an absolute limit.
- **TLC555 fails twice.** p14: a trigger held low past the end of the interval restarts the cycle,
  and a RESET+TRIG pulse "reinitiates the cycle". p17 confirms retriggering is a real mode. Then p4's
  recommended-operating table kills it for this board anyway: **only the 0–70 °C TLC555C** accepts a
  3.3 V rail; I needs 3 V, M and Q need 5 V.
- **The latch idea was evaluated and rejected, not overlooked.** Series-interlocking `/CUT_FIRE` with
  a flip-flop is the instinctive answer to "a hung MCU holds the line high". A latch has **no time
  base** — it bounds nothing about duration, and the SN74LVC1G74's asynchronous clear/preset (p11)
  comes with the same unguaranteed power-up state already booked against U_CUT1..4.

## 4. Verification actually run

```text
$ python3 docs/analysis/test_v11_monostable_candidates.py
  SOURCE HASHES VERIFIED: 6/6
  VERIFIED ON PAGE (all 6): ltc6993_1p14, sn74lvc1g123p12, sn74lv221ap10,
                           mc14528bp1, tlc555p14, sn74lvc1g74_interlockp11
25/25 passed
```

The suite is deliberately more than a schema check:

- **(a) Structure** — every safety-relevant boolean carries `{doc, printed page, quote,
  evidence_kind}`; a quote under 30 characters is rejected as a fragment; a bare boolean fails.
- **(b) Recompute** — the derived numbers are recalculated from registry inputs and compared:
  `tOUT` from NDIV and RSET, the worst-case interval from the published ±3.0 %, the energy from
  12.579 W, the single-open-leg width, and the 1.3 s bank drain. The document is not permitted to be
  its own source of arithmetic.
- **(c) Verify on page** — each quote is located on its **cited printed page** of the **hash-matched**
  source. With no cache the run prints `SKIP` and the gate **fails closed**; "not checked" never
  prints as "passed". An explicit `HBC_DATASHEET_DIR` pointing nowhere is honoured as nowhere
  rather than silently falling back — that fallback was a real defect found in this task's own gate.
- **Negative controls, one per gate** — dropped page field; workaround circuit relabelled as a device
  guarantee; RSET moved outside 50–800 k; a hand-written upper bound of 219.0 ms contradicting
  arithmetic; the retriggerable part marked qualifying; a fabricated quote; a real quote attributed
  to the wrong printed page. All seven are required to be rejected.

Three genuine failures were caught this way before publication: a `µs` vs `us` mismatch that made a
real quote unfindable, an over-narrow keyword test that rejected a correct quote, and the
cache-fallback defect above.

## 5. What still runs long — the reason this is not a safety closure

The part bounds retriggering. It does not bound its own configuration. These are all from the same
Rev. F, all cited in `unbounded_or_widening_modes`:

### 5.1 `ISET < ~500 nA` → pulse runs indefinitely (p10, p18)

> "The output pulse will continue indefinitely if ISET drops below approximately 500nA, and will
> terminate when ISET increases again."

An **open RSET**, or a cracked SET joint, turns the one-shot into a permanent ON. This is a
*hardware* failure of the very component that sets the width.

### 5.2 Mitigation: two equal RSET legs in parallel — narrows the fault, does not close it

`672 k ∥ 672 k = 336 k`. One leg open leaves 672 k: still inside 50–800 k, still ~5 µA — far above
the 500 nA stop threshold — and the width becomes **440.4 ms**, i.e. exactly 2× nominal and finite.
**Both** legs open, or SET shorted to GND, are still unbounded/zero. This is a real improvement over a
single resistor, and it is arithmetic the test recomputes; it is not a safety argument.

### 5.3 DIVCODE moving mid-pulse, and the DIVCODE-6 cliff (p15, p13)

> "if the output pulse is active during the transition, the pulse width can take on a value between
> the two settings"

DIVCODE is an internal 4-bit ADC reading a resistor divider and it **keeps monitoring** after
start-up. A rail glitch crossing a code boundary during the 220 ms pulse can move the width into the
adjacent code's range. And the worst adjacent outcome is not symmetric: **DIVCODE 6 at
`RSET = 336 k` is 1761.6 ms → 22.2 J, more than the entire 16.35 J usable bank.** The DIVCODE-5 and
DIVCODE-6 divider pairs (1000 k/523 k vs 1000 k/681 k) are **158 kΩ apart and both are valid 1 % E96
values**. In this design the DIV divider resistor value is a safety-critical component and must be
gated, not merely populated. Nothing in this document gates it.

### 5.4 Re-fire is bounded per trigger, not in aggregate

Each accepted edge produces one pulse; extra edges during the pulse are ignored (p14). But a source
that **keeps toggling** TRIG produces one pulse per accepted edge, so aggregate heating is bounded
only if the source is. The LTC6993-1 bounds pulse *width*. It does not bound pulse *count*. Claiming
otherwise would repeat the `-2`-variant error one level up, and `re_fire.verdict` in the facts record
says so in those words.

### 5.5 What is still missing, plainly

- No bench measurement at the real rail, temperature or lot. 212.5–227.9 ms is **arithmetic on
  published limits**.
- No thermal qualification: 2.59 J assumes an unmeasured 2.17 Ω wire, 5.4 V and 0.048 Ω FET.
- No series arming gate. ADR-051 §2.5.1 requires one; v11 does not have one, and this part does not
  supply one. §5.1's both-legs-open case needs it.
- LTC6993-1 **availability on LCSC / JLCPCB assembly was not checked.** The LTC6993H/MP S6-1 grades
  are the flight choices; whether they are stocked is a procurement question this task did not
  answer.
- The H/MP grade costs far more than the SN74LV221A. That is a consequence of buying a
  manufacturer-guaranteed bound, and the operator should see it as such.

## 6. Recommendation

**Adopt the LTC6993-1 (H or MP grade, S6-1) as the candidate to carry into schematic revision, with
two parallel 672 k RSET legs and a hard 1000 k/523 k DIV divider, and gate the DIV divider value.**
It is the only surveyed part that satisfies R1–R6 simultaneously, and it converts the on-time from
"whatever firmware does" to a published 227.94 ms ceiling.

**Do not** describe the cut as safe on the strength of it. The correct statement is:
*the pulse width is now hardware-bounded to 212.5–227.9 ms nominal-configuration; the configuration
itself, the RSET integrity, the trigger-source count and the arming gate are still open.*

The next cheapest honest step is not a better part — it is the **series arming gate** (§5.1/§5.5) and
a **DIV-divider value gate**, both of which are schematic work this task was not authorised to do.

## 7. Not obtained, and therefore not judged

| Part | Why | Status |
|---|---|---|
| 74HC221 / SN74HC221A | The classic dual **non-retriggerable** monostable, and the strongest remaining competitor on cost and availability. Every nexperia and TI PDF endpoint returned HTML (404 / bot wall) from this host, including via a text-extraction proxy. | **UNVERIFIED — no claim made either way** |
| CD74HC221A | TI PDF endpoint 404. | **UNVERIFIED — no claim made either way** |

Both are recorded in `not_obtained` rather than characterised from memory. **If the LTC6993-1 is
rejected on cost or availability, the 74HC221A family is the part to fetch and audit next** — on the
known-shape criterion R3, since its RC range is the question, not its retriggering.

## Reproduction

```bash
git fetch origin --quiet
git rev-parse HEAD origin/master          # 0 behind at start
python3 scripts/param_ssot_check.py       # VERDICT: PASS (exit 0)

python3 docs/analysis/test_v11_monostable_candidates.py            # 25/25, quotes verified on page
python3 -m pytest docs/analysis/test_v11_monostable_candidates.py -q  # same under pytest
HBC_DATASHEET_DIR=/nonexistent python3 docs/analysis/test_v11_monostable_candidates.py
#   -> must FAIL the quote gate: proves the verifier is not a no-op
```

Source hashes (SHA256) for all six documents are in `v11_monostable_candidates.json` →
`sources[]`, and are re-checked by the test whenever the cache is present.
