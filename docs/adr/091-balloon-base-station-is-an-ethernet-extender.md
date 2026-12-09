# ADR-091 — The balloon base station is an Ethernet extender, and that is a narrow claim

- **Status:** Accepted 2026-12-09 (operator instruction: *"don't think of it as a switch more as an
  extender … Ethernet goes into the base station. On one end, gets relayed over the balloon and comes
  out of the base station on the other end. So you can build a Ethernet network. Also please help me
  to understand the limitations."*)
- **Date:** 2026-12-09
- **Relates:** ADR-149 (base station is a control board), ADR-150 (inflator + radio on one board),
  ADR-012 (mesh networking strategy), ADR-137/090 (no RF on our laminate), ADR-157 (byte-metered
  billing), `docs/analysis/` link budgets
- **Does not supersede:** any RF or link-budget record. This ADR decides *framing and role*, not radio.

---

## 1. The decision in one paragraph

A pair of base stations with a balloon between them forms **one logical Ethernet segment** that
carries ordinary IP traffic. Each base station is an **L3 router with an Ethernet edge**, not a
transparent bridge: Ethernet in, IP forwarded over the balloon link, Ethernet out the far side. Call
it an extender. It is **not** a switch, and the distinction is not pedantry — it is what makes
billing, failure isolation and MTU handling possible at all.

## 2. What "extender" buys, and what it does not

The operator's instinct — "not a switch, more an extender" — is adopted here because it is genuinely
the better model. Three reasons:

**D1 — L3 routed, not L2 bridged.** Every base station forwards IP; none of them bridges frames.

| property | L2 bridge ("switch") | L3 router ("extender") — **chosen** |
|---|---|---|
| broadcast storms | crosses the radio; one looping frame saturates the link | contained per segment |
| MAC learning | over a lossy half-duplex link, the table thrashes | not needed |
| STP | cannot see through the radio; loops go undetected | unnecessary |
| per-byte billing | per-MAC accounting, coupled to ARP | per-flow/per-destination — natural |
| MTU mismatch | invisible, blackholes | explicitly handled at the hop |

The billing row is decisive on its own. ADR-157 meters bytes at a crossing; a bridge has no
"crossing" concept and would force the accounting to follow ARP semantics instead of packet
destinations.

**D2 — Each Ethernet edge is an ordinary IP subnet.** The near base station owns a LAN subnet and a
DHCP server; clients get leases normally. The far base station owns a different subnet. Neither is
transparent. A client cannot tell the link is a balloon, and does not need to.

**D3 — The base station terminates the radio link; it does not extend the wired domain.** The point
of the radio is to be a wire replacement for a *long, unbuildable* run of cable. That is exactly what
an extender is for. It is not a replacement for a LAN.

## 3. The hard limits — stated plainly, because this is where projects go wrong

These are **not** tuning parameters. They are consequences of physics and of the duty-cycle law, and
no amount of engineering removes them.

### 3.1 The throughput ceiling is per-radio, not per-client

The binding constraint is airtime on the balloon link, shared among every client behind the far
Ethernet port. Published profile ceilings (`reference/fips-lr2021/docs/BANDS-AND-REGULATORY.md`):

| profile | ceiling (air) | regime |
|---|---:|---|
| `eu868` 868.100 | 650 kbps | EU 1 % duty |
| `eu868-high` 869.525 | 650 kbps | EU 10 % duty |
| `us915` 915.000 | 1300 kbps | US DTS, no duty cycle |
| `eu2400` 2440.000 | 2600 kbps | 2.4 GHz ISM |

**Raw bit rate is not goodput.** Two multiplicative losses sit between them:

1. **Duty cycle.** 1 % of 650 kbps is **6.5 kbps** sustained — about **810 B/s**. 10 % gives **65
   kbps ≈ 8.1 kB/s**. This is a legal constraint, not a design choice, and it applies to *the
   transmitter*, so it caps the whole segment however many clients sit behind it.
2. **Half-duplex + framing + ARQ overhead.** An optimistic 70–80 % of the duty-limited figure is
   already good. Every retransmission spends real airtime, and ADR-157 bills it, because it is really
   spent.

So the honest summary: **one EU 1 %-duty link is a few hundred bytes per second of usable TCP**; a
10 %-duty link is a few kilobytes per second; only US/2.4 GHz gives tens of kB/s, and 2.4 GHz buys
that at +12 dBm and much shorter range.

### 3.2 Will DHCP time out for a single client?

**Correction to an earlier claim of mine, recorded here so the error does not propagate.** I said DHCP
would time out. That is only true in a specific case, and the general statement was wrong.

DHCP is a **four-packet exchange** (DISCOVER → OFFER → REQUEST → ACK) of a few hundred bytes each.
On a working link at 8.1 kB/s that is roughly **0.25–0.3 s of airtime**, and at the slowest EU
1 %-duty profile (≈810 B/s) about **2.5 s** — inside a sane timeout, but only just, which is why the
timeout must be generous rather than defaulted. For a single client on a healthy link, DHCP is not
the problem.

But three failure modes make it time out even with one client, and they are the real risk:

- **The link is not up yet.** A base station that boots, offers DHCP while the radio is still
  associating, and has a default client retry of a few seconds will fail every attempt until the link
  settles. The fix is firmware sequencing — **do not start the DHCP server until the radio path is
  proven** — not a longer timeout.
- **The first packet pays for link establishment.** If the radio path requires a handshake (peer
  discovery, channel acquisition, ARQ window fill), the first DHCP exchange absorbs that latency. Any
  timeout shorter than the establishment time fails. Again: sequencing.
- **Contention, not volume.** With several clients, airtime is shared and each exchange stretches;
  that is the case where volume genuinely causes timeouts.

**The rule for firmware:** gate the DHCP server on link readiness, and make the timeout generous
rather than the retry aggressive. A slow lease is fine; a blackholed lease makes users reboot things.

### 3.3 MTU is the failure most likely to be mistaken for "the link is broken"

The FIPS LR2021 transport carries an **MTU of 1400 bytes by default** —
`mtu: 1400` in `reference/fips-lr2021/fips/patches/0001-lr2021-transport.patch`, with the
config rejecting anything below 64. Ethernet is **1500**. A router that merely forwards
drops anything larger. The symptom is the classic one: **`ping` works, HTTP and TLS
hang**, because small packets pass and large ones die. Users conclude the link is up but
useless.

**Requirement — non-negotiable on both base stations:**
- clamp TCP MSS at the WAN/radio edge (`TCPMSS --clamp-mss-to-pmtu`, or a fixed 1400 − 40 =
  **1360**)
- emit ICMP `fragmentation needed` with the correct next-hop MTU, and do not filter it
- where a tunnel or encapsulation is added, set its MTU from **1400 minus the encapsulation
  overhead** — not from 1500

### 3.4 Latency and interactivity

A duty-cycled half-duplex link adds per-hop latency that no tuning removes, and it is variable.
Bulk transfer tolerates it; interactive sessions (SSH, remote desktop, voice) do not, at 1 % duty.
This is a property of the medium and must appear in any product description rather than being
discovered by a customer.

## 4. Can it be "a regular internet connection, even if slow"? — yes, with named exceptions

The operator asked directly whether a balloon link can be used as ordinary internet. The honest
answer is a qualified yes, and the qualifications are specific enough to test.

**It works for** protocols that are tolerant of latency and low bandwidth when sized correctly:
DNS-over-links that are up, messaging, MQTT/telemetry, SMTP, rsync of small deltas, HTTP of pages
served with small objects, SSH for command-line work at 10 % duty, software update of small packages.
This is a real, useful link. It is roughly a 1990s modem, and a 1990s modem was an internet
connection.

**It does not work at 1 % duty for:** anything with large un-tuned objects, modern media-heavy web
sites, video, large attachments, most app stores, and any client that opens a dozen parallel
connections on load (each competes for the same airtime, and the aggregate stalls).

**The levers that genuinely help** — each is engineering, not hope:

| lever | effect | cost |
|---|---|---|
| duty profile (868 → 869.525, or US/2.4 GHz) | 10× to 100× the airtime budget | regulatory band choice, range |
| local caching / proxy on the far base station | turns repeated objects into one crossing | storage, cache-invalidation complexity |
| request coalescing + connection limiting | stops one client starving the segment | config, and a policy to enforce |
| compression on the link | fewer bytes for the same object | CPU, and it must be per-crossing billable |
| MSS clamping + PMTU (3.3) | stops the ping-works-blackhole failure | mandatory, cheap |
| honest labelling | clients do not retry-storm a link that is merely slow | documentation |

**What does not help:** more clients, more radios on the same duty budget, or a bigger antenna. The
first two divide a fixed airtime budget and the third changes range, not throughput.

## 5. Consequences

**Positive.** One IP network across a gap with no cable. Ordinary unmodified Ethernet clients work
without knowing anything about radios, FIPS or Cashu. Billing attaches to a crossing, which ADR-157
already defines. Failure of the radio is a routing change, not a renumbering.

**Negative, and accepted.** Throughput is small, latency is real, and interactivity is poor at low
duty. Every one of those must be stated in a product description rather than discovered.

**Neutral / deferred.** Whether the far segment advertises its own upstream, and how a client learns
which segment it is on, are deployment questions, not framing questions. They are left to the
base-station runbook.

## 6. What would change this decision

- A measured link that cannot carry a single DHCP exchange even when gated on readiness — would mean
  the link is too slow for interactive IP, and the extender claim collapses to "telemetry only".
- A regulatory band with a duty cycle materially better than 10 % in the target jurisdiction.
- A requirement for transparent L2 (e.g. a non-IP protocol, or PXE boot over the link). That would
  need a **separate** record, because it breaks D1 and with it the billing model.

## 5. Reproduce / verify

- Profile ceilings: `reference/fips-lr2021/docs/BANDS-AND-REGULATORY.md` (table, §Profiles).
- Duty-cycle arithmetic: 650 kbps × 1 % = 6.5 kbps = 812 B/s; × 10 % = 65 kbps = 8.1 kB/s.
- MTU: **1400** (`reference/fips-lr2021/fips/patches/0001-lr2021-transport.patch`, `mtu: 1400`,
  floor 64) vs Ethernet 1500 (IEEE 802.3). Bridge framing maximum payload is 2048
  (`reference/fips-lr2021/docs/BRIDGE-PROTOCOL.md` line 14) — framing capacity is **not** the
  IP MTU, and conflating them was an error in an earlier draft of this record.
- DHCP exchange size: RFC 2131 message format; DISCOVER/OFFER/REQUEST/ACK, ~300–600 B each.
