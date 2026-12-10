# ADR-094 — MTU clamping and link-gated DHCP are mandatory where the balloon link meets IP

- **Status:** Accepted 2026-12-09 (operator asked *"You said that DHCP would time out is that if you
  have too many clients on the link or would it time out for even just a single client?"*)
- **Date:** 2026-12-09
- **Relates:** **ADR-159 (base station is a radio modem — this record implements one of its
  requirements)**, ADR-153 (two LR2021), ADR-155 (ESP32-S3), ADR-157 (byte-metered billing)
- **Supersedes:** nothing. **Does not** claim the base station is a router: it is not (ADR-159).

---

> **Correction 2026-12-10:** read §7 before applying D1–D3; local LAN DHCP
> must not be gated on WAN readiness, and transport MTU is not verified IP PMTU.

## 1. Why this needs its own record

ADR-159 decides the base station is a **radio modem presenting a transparent link**, with a host
(Banana Pi class) owning the LAN, routing and multi-WAN. That decision creates two failure modes that
are **silent** — every link and every process reports success while the user experiences a dead
network. Both are cheap to fix and expensive to diagnose, so they are mandatory rather than advisory.

They attach **wherever the balloon link meets an IP stack**: at the host's WAN interface in the
ADR-159 topology, or on the base station's own host-facing edge if a future site runs it Pi-less.

## 2. D1 — Path MTU and TCP MSS clamping are mandatory

**The mismatch.** The FIPS LR2021 transport carries an **MTU of 1400 bytes by default**
(`mtu: 1400` in `reference/fips-lr2021/fips/patches/0001-lr2021-transport.patch`, floor 64);
standard Ethernet is **1500**. Anything that forwards without handling this drops every large packet.

**The symptom, which misleads everyone.** Small packets pass, large packets die. So:

- `ping` works (small)
- DNS over UDP works (small)
- TCP handshake completes (small SYNs)
- then **HTTP/TLS hang at the first full-size data packet**

The user reports "connected but no internet". A technician sees a working ping, a valid lease and a
link that is up. This costs hours because the evidence points at the wrong layer. Recorded here so it
is recognised in seconds instead.

**Requirements:**

1. **Clamp TCP MSS** at the balloon-facing edge to fit the path: `iptables -t mangle … TCPMSS
   --clamp-mss-to-pmtu`, or a fixed value from 1400 minus IP+TCP headers (1400 − 40 = **1360**).
2. **Do not filter ICMP type 3 code 4** (`fragmentation needed`). Path MTU discovery depends on it;
   dropping it reproduces the blackhole even with clamping, for UDP and for any protocol without MSS.
3. **If an encapsulation is added** (tunnel, VPN, FIPS itself), set its MTU from 1400 **minus** the
   encapsulation overhead, and clamp again at the outer edge. Do not assume 1500 minus overhead.
4. **Never raise the edge MTU to "match"** as a fix. The constraint is the radio.

**Verification (must be run, not assumed):**

```
ping -M do -s 1200 <far side>     # passes
ping -M do -s 1472 <far side>     # fails: larger than the 1400 transport MTU
                                  # and, critically, a TCP bulk transfer still completes
curl -o /dev/null <far side>/<a few hundred KB object>   # completes, not stalls
```

The TCP test is the one that matters. `ping` alone cannot distinguish a working path from a
blackholed one.

## 3. D2 — A DHCP server must be gated on link readiness

This is the correction to my own earlier claim, and it is the answer to the operator's question.

**DHCP does not time out for a single client on a working link.** The exchange is four small
messages (DISCOVER → OFFER → REQUEST → ACK, RFC 2131, a few hundred bytes each). At 1.4 Mbps-class
goodput that is negligible; even at a slow duty-cycled profile (≈810 B/s) four ~500 B messages is
about **2.5 s** of airtime — inside a sane timeout, but not comfortably so. A single client on a
healthy link is not the problem; an impatient retry policy at 1 % duty is.

**It times out in three specific conditions, and all three are sequencing bugs:**

| condition | what happens | fix |
|---|---|---|
| DHCP server starts before the link is up | every DISCOVER is answered into a dead path; client retries are seconds apart and few | **start the DHCP server only after the radio path is proven** |
| the first exchange pays link-establishment cost | handshake, ARQ window fill, peer discovery all land on the first packets | gate on readiness; do not shorten the timeout |
| several clients contend for airtime | exchanges stretch and overlap | cap clients per segment; raise the lease time |

**D2 — The DHCP server is started by a readiness event, never by boot order.** A `link_up` signal
gates it. This costs nothing and removes the most common "it just doesn't work" report on a slow link.

**In the ADR-159 topology this is the host's job**, not the base station's — the Pi runs the DHCP
server for the LAN. The requirement therefore reads: *the host must not serve leases on a WAN whose
modem link is not up.*

**D3 — Be generous with lease time, strict with readiness.** Long leases reduce renewal traffic on a
link where every packet is expensive; readiness gating prevents the failure that long leases would
otherwise hide.

## 4. Consequences

**Positive.** The two most misleading failure modes are eliminated by configuration that is written
down and testable. A link that is merely slow is not mistaken for a link that is broken.

**Negative, accepted.** Clamping and ICMP policy are per-edge configuration that must be applied and
re-applied after a firmware/config reset. That is a runbook item, and it is why this is an ADR rather
than a README note.

**Neutral.** The exact MSS value is a deployment constant derived from 1400; it should be computed,
not hardcoded by hand, so that a future MTU change does not silently invalidate it.

## 5. What would change this decision

- A transport MTU raised to 1500+ (would remove the mismatch, and is a much larger change — it
  affects every hop, not just the edge).
- A link layer that fragments transparently and correctly at this scale, which no current hop proves.
- Clients that cannot be configured for a smaller MTU *and* protocols that need PMTUD blocked — those
  are incompatible, and the answer is to fix the ICMP policy rather than to break PMTUD.

## 6. Correction history

An earlier draft of this record asserted a **1280-byte** transport MTU and that the base station was
an L3 router with a client-facing LAN. Both were wrong and are corrected here: the MTU is **1400**
(verified in the patch above), and the base station is a **modem**, not a router (ADR-159). The
draft's ADR-091/092/093 were deleted rather than merged, because ADR-159 governs those questions and
leaving two records would have created an unnamed contradiction.

## 7. Amendment — 2026-12-10: DHCP scope and MTU premise correction

**Technical correction, not an implementation claim.** This section supersedes
D2/D3's blanket WAN-readiness gating and §3's “all three are sequencing bugs” /
“does not time out for a single client” claims. In ADR-159's routed topology,
local LAN DHCP does not cross the radio: keep it available during WAN outage.
Gate WAN forwarding/readiness indications instead. If DHCP is deliberately remote
across L2 extension or a relay, loss, scheduling and outage can exhaust even one
client's retries; RFC 2131 §4.1 requires backoff suited to the internetwork.
Long leases do not repair packet loss or prove readiness. 2000 B / 812.5 B/s is
2.462 s of ideal serialization against an average budget, not wall-clock assurance.

This also supersedes D1's universal derivation from 1400, its unconditional large-
packet-drop claim, and §4's fixed deployment premise. `LinkConfig.mtu = 1400` is
a transport setting, not demonstrated IP PMTU. Account for encapsulation at the
correct layer and test fragmentation/reassembly and PMTUD. Allow IPv4 ICMP type
3/code 4 and ICMPv6 type 2; MSS affects TCP only (1400-byte verified IP PMTU yields
base-header ceilings 1360 IPv4 / 1340 IPv6). Preserve the requirement to handle
MTU and verify bulk traffic, and preserve the host/modem separation.

[ADR-091](091-ordinary-internet-over-slow-radio.md) supplies primary protocol
sources and proposes the service qualification contract. It does not assert
acceptance or completion of that new policy. The earlier deleted draft numbered
091 in §6 is not the newly allocated record linked here.
