# ADR-094 — MTU clamping and link-gated DHCP are mandatory on a base station Ethernet edge

- **Status:** Accepted 2026-12-09 (consequence of ADR-091; operator asked *"You said that DHCP would
  time out is that if you have too many clients on the link or would it time out for even just a
  single client?"*)
- **Date:** 2026-12-09
- **Relates:** ADR-091 (extender role), ADR-092 (SBC), ADR-093 (failover)
- **Supersedes:** nothing. This record exists because two specific misconfigurations make the
  extender look broken while every component reports healthy.

---

## 1. Why this needs its own record

ADR-091 says the base station is an L3 extender. That decision creates two failure modes that are
**silent** — every link and every process reports success while the user experiences a dead network.
Both are cheap to fix and expensive to diagnose, so they are mandatory rather than advisory.

## 2. D1 — Path MTU and TCP MSS clamping are mandatory

**The mismatch.** The FIPS LR2021 transport carries an **MTU of 1400 bytes by default**
(`mtu: 1400` in `reference/fips-lr2021/fips/patches/0001-lr2021-transport.patch`, floor 64);
standard Ethernet is **1500**. A router that forwards without handling this drops every large
packet.

**The symptom, which misleads everyone.** Small packets pass, large packets die. So:

- `ping` works (small)
- DNS over UDP works (small)
- TCP handshake completes (small SYNs)
- then **HTTP/TLS hang at the first full-size data packet**

The user reports "connected but no internet". A technician sees a working ping, a valid lease and a
link that is up. This costs hours because the evidence points at the wrong layer. Recorded here so it
is recognised in seconds instead.

**Requirements, both base stations:**

1. **Clamp TCP MSS** at the radio-facing edge to fit the path: `iptables -t mangle … TCPMSS
   --clamp-mss-to-pmtu`, or a fixed value from 1400 minus IP+TCP headers (1400 − 40 = **1360**).
2. **Do not filter ICMP type 3 code 4** (`fragmentation needed`). Path MTU discovery depends on it;
   dropping it reproduces the blackhole even with clamping, for UDP and for any protocol without MSS.
3. **If an encapsulation is added** (tunnel, VPN, FIPS itself), set its MTU from 1400 **minus** the
   encapsulation overhead, and clamp again at the outer edge. Do not assume 1500 minus overhead.
4. **Never raise the Ethernet MTU to "match"** as a fix. The constraint is the radio, and lowering the
   Ethernet edge is legitimate where the client set can be controlled.

**Verification (must be run, not assumed):**

```
ping -M do -s 1200 <far side>     # passes
ping -M do -s 1472 <far side>     # fails: larger than the 1400 transport MTU
                                  # and, critically, a TCP bulk transfer still completes
curl -o /dev/null <far side>/<a few hundred KB object>   # completes, not stalls
```

The TCP test is the one that matters. `ping` alone cannot distinguish a working path from a
blackholed one.

## 3. D2 — The DHCP server must be gated on radio link readiness

This is the correction to my own earlier claim, and it is the answer to the operator's question.

**DHCP does not time out for a single client on a working link.** The exchange is four small
messages (DISCOVER → OFFER → REQUEST → ACK, RFC 2131, a few hundred bytes each). At the slowest EU
profile (≈810 B/s) that is about **2.5 s** of airtime, and ~0.25 s at 8.1 kB/s — inside a sane
timeout, but not comfortably so at the low end. A single client on a healthy link is not the problem;
an impatient retry policy at 1 % duty is.

**It times out in three specific conditions, and all three are sequencing bugs:**

| condition | what happens | fix |
|---|---|---|
| DHCP server starts before the radio path is up | every DISCOVER is answered into a dead path; client retries are seconds apart and few | **start the DHCP server only after the radio path is proven** |
| the first exchange pays link-establishment cost | handshake, ARQ window fill, peer discovery all land on the first packets | gate on readiness; do not shorten the timeout |
| several clients contend for airtime | exchanges stretch and overlap | cap clients per segment; raise the lease time |

**D2 — The DHCP server is started by a readiness event, never by boot order.** A `link_up` signal from
the radio layer gates it. This costs nothing and removes the most common "it just doesn't work"
report on a slow link.

**D3 — Be generous with lease time, strict with readiness.** Long leases reduce renewal traffic on a
link where every packet is expensive; readiness gating prevents the failure that long leases would
otherwise hide.

## 4. Consequences

**Positive.** The two most misleading failure modes are eliminated by configuration that is written
down and testable. A link that is merely slow is not mistaken for a link that is broken.

**Negative, accepted.** Clamping and ICMP policy are per-edge configuration that must be applied on
both ends and re-applied after a firmware/config reset. That is a runbook item, and it is why this is
an ADR rather than a README note.

**Neutral.** The exact MSS value is a deployment constant derived from 1400; it should be computed,
not hardcoded by hand, so that a future MTU change does not silently invalidate it.

## 5. What would change this decision

- A transport MTU raised to 1500+ (would remove the mismatch, and is a much larger change — it
  affects every hop, not just the edge).
- A link layer that fragments transparently and correctly at this scale, which no current hop proves.
- Clients that cannot be configured for a smaller MTU *and* protocols that need PMTUD blocked — those
  are incompatible, and the answer is to fix the ICMP policy rather than to break PMTUD.
