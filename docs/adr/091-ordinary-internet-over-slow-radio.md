# ADR-091 — Ordinary Internet over slow radio, with Ethernet edges

- **Status:** Proposed — implementation and end-to-end qualification outstanding
- **Date:** 2026-12-10
- **Relates:** [ADR-159](159-base-station-is-a-radio-modem.md), [ADR-094](094-mtu-clamping-and-link-gated-dhcp.md), [ADR-157](157-byte-metered-billing.md)
- **Supersession scope:** the dated amendments in ADR-094/159 correct their stated
  technical premises; this record proposes the service and qualification policy.

## Context and evidence

Ethernet negotiation speed is local, not a promise of WAN capacity. A slow WAN
can carry ordinary IP Internet; speed mismatch alone prohibits neither routing
nor bridging. A bridge forwards L2 frames by MAC address, not by equal port speed
([Linux bridge documentation](https://docs.kernel.org/networking/bridge.html)).
ADR-159 owns modem/tracker versus host responsibilities; ADR-094 owns edge MTU
handling. Neither defines an honest, qualified slow-Internet service contract.

The [bench RX analysis](../rp2040/esp32-vs-rp2040-rx-analysis-2026-07-27.md)
reports 1377 kbps RX (table near line 26), **not** production Internet goodput
through two radio hops. No rate, reachability, latency or availability is promised
by this ADR, and no new hardware or CI change is authorised by it.

## Decision — proposed service contract

1. Support ordinary IPv4/IPv6 Internet as a design goal: client LAN → Linux router
   → Ethernet modem → radio/balloon relay → far modem/router → Internet uplink.
   Routing, firewalling, address allocation, DNS and optional IPv4 NAT belong on
   the Linux hosts; the modem retains radio, tracker and link adaptation duties.
   This preserves ADR-159's separation without claiming a deployed data path.
2. Prefer **routed subnets** to keep LAN broadcasts off the scarce WAN. An explicit
   L2 extension is optional, not impossible: it needs frame transport, loop and
   broadcast/multicast controls and separate qualification. Byte metering is
   possible at L2; choose the accounted layer, directions, overhead and retry
   semantics explicitly under ADR-157, not an invented requirement for L3 routing.
3. Keep local LAN DHCP available during radio/WAN outage. In the routed topology
   its exchanges stay local; gate WAN forwarding/readiness indications, not LAN
   leases. DHCP across a bridge or relay is a different topology: even one client
   can exhaust retries due to loss, scheduling delay or outage, not just startup
   order ([RFC 2131 §4.1](https://www.rfc-editor.org/rfc/rfc2131#section-4.1)).
4. Treat available **bidirectional payload service** as the bottleneck, shared by
   clients, radio control, billing and reverse TCP ACKs. Two sequential equal-rate
   store-and-forward hops sharing airtime have an ideal R/2 ceiling before other
   costs; independent simultaneous links can pipeline, subject to interference,
   isolation and scheduling. Two radios alone do not prove full-duplex capacity.
5. Shape ingress to measured sustainable service; use per-client/per-flow fairness
   and queues bounded in both bytes and maximum residence time. Qualification must
   select and record those bounds; no tuned values are claimed here. Reserve
   control/ACK capacity and expose congestion/outage rather than growing queues.
6. Cache DNS with TTL correctness (including expiry during outage). Compression
   helps only compressible plaintext before encryption; already-compressed data
   and TLS ciphertext offer no general gain. Application-authorised caching can
   save repeat transfers; transparent HTTPS caching is not assumed or required.
7. Higher antenna gain can improve SNR, retries and attainable modulation/rate,
   subject to pointing and EIRP constraints; it does not remove duty-cycle limits.
   Bonding can help with independent capacity, suitable scheduling and cooperating
   endpoints (or a remote aggregator); shared bottlenecks, asymmetry and reordering
   can erase gains. It is neither guaranteed aggregation nor inherently impossible.

## Rate and MTU budgets, not promises

Raw rate × permitted duty fraction is only conditional arithmetic: for an
illustrative 650000 bit/s at 1%, 6500 bit/s = 812.5 B/s **before** protocol,
retries, contention and multi-hop costs. 2000 B / 812.5 B/s ≈ 2.462 s is ideal
serialization against that average budget, not DHCP wall-clock time or airtime.
Duty windows and transmission scheduling can dominate delay. Neither this example
nor older profile tables establishes legality: jurisdiction-specific review must
cover frequency, occupied bandwidth, power/EIRP, duty/access rules and use case.

The [transport patch](../../reference/fips-lr2021/fips/patches/0001-lr2021-transport.patch)
sets `LinkConfig.mtu = 1400` and limits submitted frame length; that is **not** a
universally verified IP path MTU. Derive a per-direction, per-layer budget for
Ethernet/VLAN, FIPS/tunnel headers, authentication tags and link fragmentation;
subtract overhead only at the layer that carries it, not twice. Verify the resulting
IP MTU through every hop. Preserve IPv4 ICMP fragmentation-needed (type 3/code 4,
[RFC 1191](https://www.rfc-editor.org/rfc/rfc1191)) and ICMPv6 Packet Too Big (type 2,
[RFC 8201](https://www.rfc-editor.org/rfc/rfc8201)); IPv6 needs a link capable of
1280-byte packets ([RFC 8200 §5](https://www.rfc-editor.org/rfc/rfc8200#section-5)),
with lower-layer adaptation if necessary. MSS adjustment helps
**TCP only**, not UDP/QUIC: if verified IP PMTU is 1400, base-header MSS ceilings
are 1360 for IPv4 and 1340 for IPv6; options/extensions reduce usable data further.
No fixed 1360 rule substitutes for PMTUD or validates the whole path.

## Qualification gate — future work, NOT RUN

Before claiming support for a deployment, publish commands, configurations, packet
captures and results for its exact hardware/firmware, topology, encapsulations,
radio profile, lawful operating conditions, client count and test duration:

- Local DHCP acquisition/renewal and LAN reachability during WAN startup/outage;
  if offered, separately test remote DHCP across the actual bridge/relay.
- DNS (cold/warm/expired cache), HTTPS, interactive SSH, bulk TCP and paced UDP,
  separately over IPv4 and IPv6, both directions, one and simultaneous clients.
- MTU boundary probes, TCP/UDP payload sweeps and ICMP/PTB delivery; deliberately
  blocked PMTUD, loss, burst loss and asymmetry to expose black holes, not just ping.
- Saturation with queue byte/time bounds, drops, RTT percentiles, useful goodput,
  airtime/ACK/control share and fairness recorded; outage/reconnect recovery,
  stale routes/sessions and optional bonding/L2-extension behaviour.

Define pass thresholds before each run, retain failures, and distinguish emulation,
bench and field evidence. This docs PR runs none of these network qualifications.

## Consequences and alternatives

Ordinary applications need no custom protocol, but some will be unusably slow or
fail their own timeouts. Routed subnets cost host configuration but isolate broadcast
load. Reject both “Ethernet means broadband” and “slow radio cannot be Internet”.
Retain L2 extension as a tested option; revise the preferred topology only on evidence
that its operational benefit exceeds the broadcast/latency cost. Rollout is a future
host/link implementation followed by the qualification gate, not a readiness claim.
