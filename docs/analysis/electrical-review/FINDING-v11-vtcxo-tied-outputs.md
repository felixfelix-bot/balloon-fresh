# FINDING: two LoRa2021 regulator outputs tied on one net (v11), and the pad-13 rule tension

Measured 2026-12-12 from a worktree pinned to `origin/master` = `c6e86d82`, 0 commits
behind. Netlist verified current: `kicad-cli sch export netlist` of
`v11_flight.kicad_sch` reproduces `v11_flight.net` node-for-node (**0** diff lines on
sorted `(ref, pin)` pairs), so this is a source defect, not a stale artefact.

## Defect: `/VTCXO_VNTC` ties two regulator outputs

`v11_flight.net` carries exactly two nodes on `/VTCXO_VNTC`:

- `U3.13` — LoRa2021 VTCXO, a **regulator OUTPUT** (NiceRF V1.3 §7: pad 13 VTCXO "can
  provide power for an external TCXO")
- `U_C.13` — the same output on the second LoRa2021

No load, no third node. Two regulator outputs shorted together is never a load: whichever
sits lower sinks the other's current.

The **correct** arrangement is in `v10_flight.net`, where the same net is `R_NTC1.1` +
`U3.13` — one output feeding the ADR-058 divider load. `R_NTC1` does not appear anywhere
in the v11 netlist, although `build_flight_sch.py` still defines that divider on this net.

Origin is visible in the v11 registry itself: `connectivity/v11_pinmap.reg` lines 109 and
166 both assign `/VTCXO_VNTC` with the comment `# v9 netlist (unclassified)`. The v11
generator (`build_v11_sch.py`) emits from the registry, so the tie is inherited, not
introduced by the emitter.

## Why the gate could not see it

`tracker/hardware/netlist_pad_map.py` graded VOUT **per pad**. A VOUT pad on a
signal-class net produced a NOTE ("an external TCXO load"), never a defect — so one
output with a load and two outputs tied together were indistinguishable, and the gate
printed two separate benign notes on `U3` and `U_C` for the same broken net.

Now fixed: `vout_ties()` is a **net-level** rule. One finding per net, naming every tied
output. v11 defect count went 10 → 11; v2 stays `PASS` (25 components, 106 nodes, 0
defects). Controls: positive (two outputs), three negatives (output+load, one output
alone, outputs on different nets), one-finding-for-three-outputs, a mutation control that
kills the rule, and an assertion against the real committed v11 netlist.

## Unresolved tension: pad 13 cannot legally carry a load under the current table

The same gate's `LoRa2021_Castellated` table sets `assignments: 13`, equal to its
`mandatory` set, and lists pad 13 in `omitted`. The exact-set check therefore refuses
**any** connection to pad 13 — including the v10 arrangement of one output plus a passive
load, which is the arrangement the datasheet describes and which the v11 fix would
naturally restore.

So the two rules disagree about the legal design:

- `check_module` says pad 13 must be OPEN (no load).
- `vout_ties` says at most ONE output per net (a load is fine, a second output is not).

Both are correct about their own concern. What is missing is a recorded decision about
whether this design carries an external TCXO/NTC divider **at all**. If it does, the
table needs `assignments` and the pad-13 omission revised together, with the decision
cited. Until then, v11's pad-13 net has no legal target: open fails the dataclass, tied
fails the tie rule, loaded fails the exact-set count.

**This is a design decision for the operator, not a gate fix.** The tie rule is
unambiguous and landed; the pad-13 table is deliberately left unchanged because changing
it would choose a hardware configuration on the operator's behalf.

## Scope

This does NOT prove ERC, DRC, schematic-to-board parity, routing or fabrication
readiness for v11, and v11 has no PCB. No board file was modified.
