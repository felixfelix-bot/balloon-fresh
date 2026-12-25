# Order-readiness: ground station, flight board, prestretch rig, satellite/gimbal

**Status:** measured audit, 2026-12-25. Answers the operator's four questions.
**Nothing here is orderable.** Every "done" below cites a file path or a command.

**Pinned to `origin/master` @ `8194971f`.** The shared clone `~/repos/balloon-fresh` was
**2,067 commits behind** when I started — the exact stale-tree hazard AGENTS.md records.
All facts below come from a fetch-clean worktree, not the shared clone.

---

## 1. Ground station — NOT orderable, and the blocker is not the connectors

| item | state | evidence |
|---|---|---|
| netlist | 25 parts, **unrouted** | `base_station_v2.net` |
| routing | **18 nets open** at strict widths; no setting gives clean copper + complete routing | `docs/fab/BASE-STATION-ROUTING-HONEST-STATE.md` |
| hand-route attempt | **made it worse** (770 → 829 violations, 18 → 13 open) | same |
| schematic/PCB | netlist-only; no routed board of record | — |
| field-serviceability | FS1 **PARTIAL** — connector pair selected, 5 gates open | ADR/interface docs, PR #838 |
| host uplink | **decided** (USB CDC-NCM first, W5500 as option) — not implemented | ADR-166 |

**So the ground station is blocked on routing and on the FS gates, not on a missing part.**
The honest summary: it is a netlist with a decided architecture, no routed copper, and one
open routing backlog of the same class already solved once on this board (103 → 0).

## 2. Minimal flight board — NOT orderable, blocked on routing + one RF question

| item | state | evidence |
|---|---|---|
| board | `hub_board_v9` 70.15 × 70.15 mm, **57/59 nets routed** | `FAB-REVIEW-STATE.md` |
| exit items | **4 of 6 closed**; item 3 (**edge drawing, 5 defects, 2 not closable by drawing**) and item 5 (merge) open | same |
| gates | netlist integrity **pass**; ERC **exit 1, 19 errors all dispositions**; fab_grade **NOT ORDERABLE**, 4 unconnected, 154 violations | same |
| BOM | **14/14 lines verified** with real LCSC numbers, incl. the TPS7A02 "P" suffix near-miss | `BOM-ORDER-READY.md` |
| assembly | 30 placements, **11 DNP**, DNP flags actually applied | `ASSEMBLY-PARTIAL.md` |
| v11 (newer) | **81 unconnected, 18 copper_edge_clearance, 11 lib_footprint_mismatch** — a routing backlog, not a design defect | `V11-VERDICT.md` |
| RF | **no RF net joins two pads on any radio site** — by design (ADR-137) | same |

**The minimal flight board's blocker is routing completion plus the edge-drawing defect.**
The BOM is genuinely ready; the copper is not.

## 3. Prestretch rig — furthest from ready, and its blocker is physical, not electrical

`docs/prestretch/ROADMAP.md` — six deliverables, **all unchecked**:

1. Firmware acquisition and safety implementation — **not started** (host validator tested, firmware not)
2. Pneumatic/electrical protection design — **not started**; pump selection withdrawn with the old target
3. **Gate M** measurement qualification — not run
4. **Gate S** independent protection — not run
5. **Gate E** envelope limits — not run; **numerical balloon limits UNKNOWN**
6. Integrated leak/prestretch validation — not run

Blockers that are not code: **no approved inflation pressure exists**, and M/S need a rated
fixture plus independent reference that is not on the bench. `STATUS-balloon-pre-stretching.md`
also records **no helium source** and the BMP280 not wired.

**This track needs hardware and a decision, not more analysis.** Nothing I can do from here
moves it.

## 4. Satellite & gimbal

**Satellite (QO-100 receive-first)** — `docs/analysis/QO100-RECEIVE-FIRST.md`, ADR-159 amendment.
Direction accepted; **hardware not built or bench-verified**. Needs a fixed dish, PLL LNB,
rated LNB power injector with DC-blocked SDR port, USB SDR, Linux host. Exact LNB selection
explicitly **open** (must verify RF coverage, LO stability, polarisation, connector impedance,
SDR IF coverage). No purchase, no transmission approval.

**Gimbal/positioner** — four ADRs exist, and **three are PROPOSED, one accepted**:

- ADR-077 (**accepted**): print the structure, **buy** the gearing, self-locking worm mandatory
- ADR-076 (**proposed**): stow-on-wind survival policy, anemometer cutoff, mechanical latch
- ADR-081 (**proposed**): tier ladder, recommended option B ≈ €735 — **operator has not selected a tier**
- ADR-083 (**proposed**): 2.4 GHz reflector must be a **bought** production Ku offset dish
- ADR-084 (**accepted**): level control — manual/commanded is the baseline, AGC is an enhancement

**Blocked on:** an operator tier selection, and the tracker mechanics resolved before the
outline can be derived (ADR-159 §11 says exactly that).

---

## 5. The USB finding — my own claim was wrong, corrected

I said Harwin HT019 might close the USB gate for the FS1 connector. **Read the report. It does not.**

- Tested parts: **M80-8671005 / M80-8871005 — L-Tek latched**. We selected **J-Tek jackscrew**
  (`M80-5101642`/`M80-4001642`). Harwin says results are *"representative of the Datamate range"*,
  which is a family statement, not a test of our pair.
- **Measured differential impedance ≈ 105 Ω against USB's 90 Ω target.**
- Harwin's own conclusion, verbatim: *"very close to meeting the requirements of USB2.0"* —
  and the independent test house: *"**marginally outside the spec for USB 2.0**"*.
- Insertion loss: −3 dB at **1750–1800 MHz**, so 480 Mbps USB HS signalling is attenuated.

**Consequence:** the S3's USB pair through this connector is **not** a qualified USB 2.0 channel.
Either accept USB full-speed-only over it, route the USB pair on a dedicated connector, or
put the S3 on a different interconnect. **This is a new open item, and it invalidates my
"HT019 may close the USB gate" suggestion.**

## 6. What actually has to happen, in order

1. **Flight + ground: finish the routing** — the same FreeRouting-plus-nudge pass that took the
   base station 103 → 0 unconnected. Both boards are blocked here and nowhere else for copper.
2. **Hub v9 item 3** — resolve or record the edge-drawing defect (2 of 5 not closable by drawing).
3. **FS2/FS4** — decide the USB path given the 105 Ω / −3 dB finding above.
4. **FS5/FS6** — pull-out, mis-mate and local temperature rise: bench work, needs parts in hand.
5. **Prestretch** — needs a helium source, a wired rig, and an inflation-pressure decision.
   Not a software task.
6. **Satellite/gimbal** — needs an operator tier selection before mechanics or outline.

## 7. Honest verdict

**Nothing is orderable today.** The two PCBs are blocked on routing (a known, previously-solved
class of work), the flight board additionally on one drawing defect, and the prestretch rig on
physical equipment and a missing limit. The gimbal is blocked on a tier decision that is yours.

The one thing I got wrong this session is corrected in §5: **the Datamate pair is marginally
outside USB 2.0**, by Harwin's own test house. That had to be said rather than left as a hope.
