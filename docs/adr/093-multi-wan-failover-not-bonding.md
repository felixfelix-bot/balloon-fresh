# ADR-093 — Multi-WAN failover, not bonding, with the balloon path as the resilient member

- **Status:** Accepted 2026-12-09 (operator question: *"multiwan bonding can run on the banana pi"*)
- **Date:** 2026-12-09
- **Relates:** ADR-091 (extender role, throughput limits), ADR-092 (SBC as separate box),
  ADR-157 (byte-metered billing)
- **Supersedes:** nothing

---

## 1. The decision

**The SBC runs multi-WAN failover with per-flow policy routing. It does not run link bonding.**

Specifically:
- **D1 — Failover:** pick a working path, switch when one dies. mwan3, or an equivalent policy router.
- **D2 — Per-flow policy:** a flow stays on the path it started on. Path changes happen between flows,
  not inside them where possible.
- **D3 — The balloon link is a member, ideally the last-preference member**, chosen for resilience,
  not for aggregate capacity.
- **D4 — Bonding (MPTCP, OpenMPTCProuter-style link aggregation) is rejected** for the balloon link.

## 2. Why failover and bonding are not the same product

This distinction is the whole record. They get conflated because both are "multi-WAN", but they solve
different problems and only one of them is achievable here.

| | failover | bonding |
|---|---|---|
| goal | a link that survives | more capacity than any single link |
| far-end cooperation | **none** | **required** (a MPTCP proxy or a peer that speaks it) |
| works with dissimilar paths | yes | poorly — needs similar RTT and no huge reordering |
| failure mode | brief reconnect | worse than the slowest member |
| shippable alone | **yes** | no |

**D5 — Failover is shippable; bonding is not, on this link.** A single TCP flow split across paths
that differ by seconds of latency and by orders of magnitude in bandwidth will suffer head-of-line
blocking on the reordering buffer. The measured claim to make is not "faster"; it is "still works
when the fibre is down". That is a real product, and it is the product the balloon link can actually
deliver.

## 3. Ordering matters, and it is the opposite of the intuitive one

A tempting reading is "the balloon adds capacity, so bond it in". Both halves of that are wrong here:

- It adds **very little** capacity (ADR-091: a few hundred B/s to a few kB/s at EU duty cycles).
- It has the **worst** latency and loss profile of any member.

So it belongs **last** in preference order, and its job is to be the member that is still up. A
failover policy that reaches for the balloon first, because it is always connected, will make the
whole system feel broken while the good links idle.

**D6 — Explicit rule:** balloon path is used when no terrestrial path is healthy, and for traffic
explicitly routed to it (telemetry, mesh control, testing). Not for general egress while fibre is up.

## 4. What "bonding" would actually require, for the record

If this is ever revisited, the requirements are concrete and none of them are met today:

1. A cooperating **far-end endpoint** — a VPS or the `fips-exit` host — running the other half of the
   MPTCP proxy. Both base stations alone cannot bond anything.
2. **Comparable RTT** across members, or a scheduler that survives reordering. With a duty-cycled
   half-duplex radio this is a research problem, not a configuration.
3. **Byte accounting that survives splitting.** ADR-157 meters per crossing. A flow split across two
   paths crosses differently on each, and the ledger must attribute per path — solvable, but it is
   work, and it is wasted work if the link is last-preference anyway.
4. **Backpressure that does not punish the good link.** The scheduler must fail fast on the slow
   member; otherwise one stalled balloon subflow stalls the aggregate.

## 5. Consequences

**Positive.** Ships with standard Linux tooling. No far-end dependency. Honest marketing: "keeps
working when the primary link fails" is measurable and true. Failure behaviour is a routing change,
which is well understood.

**Negative, accepted.** No aggregate speedup. During a failover, existing flows break (D2 limits the
damage but does not eliminate it). Policy routing is more configuration than a bonded interface, and
must be tested per flow class.

**Neutral.** Which specific terrestrial paths are members (fibre, LTE, Starlink) is a deployment
choice, not an architectural one.

## 6. What would change this decision

- A measured balloon path with **stable, low** RTT — would make bonding technically plausible, though
  D6's last-preference ordering would still hold on capacity grounds.
- A cooperating far-end endpoint deployed for another reason, removing requirement 1.
- A customer requirement for aggregate bandwidth across dissimilar links, which would need a
  different product with a different name.
