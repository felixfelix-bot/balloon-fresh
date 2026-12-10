# QO-100 receive-first: acceptance gates

**Status: receive-first design direction accepted; hardware not built or bench-verified here.** No purchase, hardware
actuation, transmission or service approval follows from this document.
[ADR-159](../adr/159-base-station-is-a-radio-modem.md#accepted-amendment--2026-12-10-receive-first-qo-100-path)
owns the host/peripheral architecture; the [README diagram](../../README.md#receive-first-qo-100-and-balloon-paths)
shows the independent receive, future transmit and developmental balloon paths.

## Receive first, without waiting for the carrier

Use a fixed dish, compatible off-the-shelf PLL LNB, properly rated LNB power
injector with a DC-blocked SDR port, USB SDR and Linux host. The receiver is
independent of the project's custom carrier. One bidirectional Ethernet link
connects the host to the LAN; USB carries the SDR data. It is not necessary to
provide separate RX and TX Ethernet cables.

The NB downlink is 10.4895–10.490 GHz. **Computed conditional example:** subtracting
a 9.75 GHz LNB local oscillator gives 739.5–740 MHz IF. Exact LNB selection is
open: verify actual RF coverage, oscillator frequency/stability, polarisation,
connector impedance and SDR IF coverage, not just a generic satellite-TV label.
[BATC's receive/alignment guidance](https://wiki.batc.org.uk/Es%27hail-2_Basic_Information)
describes SDR reception around 739/740 MHz; its example is not our parts approval.

Converted RF and supply DC coexist on the LNB-side coax only. Select injection
voltage/current and protection for the exact LNB; a normal SDR bias tee is
insufficient for a typical LNB. Verify that the RF output to the SDR blocks DC
before attachment. Check cable loss, supply droop, connector ratings and grounding.

**Local RX is not WebSDR:** a WebSDR is somebody else's receiver accessed over the
Internet. It can help observe signals, but neither proves our RF chain nor gives
us an Internet-independent reception path. Local reception rules are site-specific;
there is no blanket Europe-wide licence assertion here.

## What the optional transmitter does not inherit

RX and TX can share a host and its LAN Ethernet connection, not an ordinary RF
splitter. A shared dish needs a purpose-designed dual-band feed; otherwise keep
suitable receive and transmit antenna systems separate. Future TX needs its own
compatible modem, qualified filtering and PA only if justified, and a suitable
2.4 GHz feed. **LR2021 SDR at 2.4 GHz remains UNVERIFIED** for this use: a matching
frequency range does not demonstrate a compliant narrowband waveform.

The [AMSAT-DL NB operating guidelines](https://amsat-dl.org/en/p4-a-nb-transponder-bandplan-and-operating-guidelines/)
allow at most 2.7 kHz occupied bandwidth, with narrower limits in some segments,
beacon/guard-band protection and power limits. They prohibit gateway traffic and
relaying outside the specifically permitted disaster arrangements. Such arrangements
need both operator and regulatory permission. Receive capability or an amateur
licence alone does not authorise an automated, encrypted or commercial gateway.
A coordination/rendezvous use is only a proposal for operator/regulatory assessment;
**QO-100 NB is not a high-rate FLRC/FIPS transport path**. Simultaneous downlink
monitoring and RX protection/isolation also need qualification for any future TX.

GEO means a stationary pointing direction, not global coverage or an always-on
guarantee. Actual footprint, local line of sight, weather, station power, frequency
stability and service availability constrain use. The balloon relay remains a
separate developmental path, not a ready service.

## Evidence required before progressing

- [ ] **RX selection/safety:** record exact dish/LNB/injector/SDR models, RF/IF and
  power requirements; measure supply and DC isolation safely before SDR attachment.
- [ ] **Local receive demonstration:** document site/pointing, capture an identified
  beacon, decode where applicable, and record stability/drift over a declared test
  interval. Keep raw captures and distinguish remote WebSDR observations.
- [ ] **Host integration:** demonstrate USB acquisition and LAN access on the selected
  Linux host; measure dropouts and resource use. This says nothing about balloon
  two-hop throughput or satellite TX.
- [ ] **Separate TX decision:** obtain waveform/hardware evidence, spectral and power
  measurements, feed/isolation assessment, downlink monitoring and explicit review
  of applicable licence, operator rules and proposed traffic before enabling TX.

Roadmap context: [hardware delivery roadmap](HARDWARE-DELIVERY-ROADMAP.md).
The receive-only milestone is also proposed in [PR #802](https://github.com/felixfelix-bot/balloon-fresh/pull/802);
that in-flight roadmap change is not merged evidence or an implementation dependency.
This document adds acceptance boundaries without editing its author's roadmap work.
