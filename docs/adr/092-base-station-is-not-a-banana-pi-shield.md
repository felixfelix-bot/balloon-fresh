# ADR-092 — Base station is a separate board, not a Banana Pi shield

- **Status:** Accepted 2026-12-09 (operator question: *"Would it make sense to turn the base station
  board into a shield for a banana pi so that multiwan bonding can run on the banana pi and it can use
  the base stations for interfacing with the balloons? Perhaps then the base station would be more of a
  controller for the antenna tracker and for the radios so that they can be exposed over Ethernet."*)
- **Date:** 2026-12-09
- **Relates:** ADR-091 (base station is an Ethernet extender), ADR-149 (control board re-scope),
  ADR-150 (inflator + radio on one board), ADR-137/090 (no RF copper on our laminate),
  ADR-155 (ESP32-S3 is the fleet MCU)
- **Supersedes:** nothing. This records a form-factor decision that was previously implicit.

---

## 1. The decision

**The base station stays a standalone board. It is not a Raspberry-Pi/Banana-Pi shield.**

The SBC (if present) and the base station are **two boxes joined by a cable** — USB or UART for
control, Ethernet for the data path. They are not one assembly.

## 2. Why — four independent reasons, any one of which is sufficient

**D1 — RF hygiene.** ADR-137 and its enforcement record ADR-090 exist because our laminate must carry
no RF design; antennas attach at the module. A HAT/shield form factor puts the radio module
**centimetres** from an SBC's switching regulators, DDR traces and gigabit PHY. That is the exact
coupling the keep-out rules were written to prevent, and a shield reintroduces it at the worst
possible distance. The radio wants to be at the antenna; the SBC wants to be wherever the network
equipment is. Those are usually not the same place, and a shield forces them together.

**D2 — Failure coupling.** A shield makes the radio's lifetime equal to the SBC's. A dead Pi — a very
common failure, and a cheap one — takes the radio out of service. Conversely an RF fault or a
soldering rework on the radio board means disturbing the SBC's enclosure, power and OS install.
Separate boxes let either half be swapped in minutes.

**D3 — Mechanical and serviceability.** Mast-mounted or pole-mounted radio hardware must be
weatherproofed, earthed and mechanically restrained; an SBC in the same enclosure brings heat, a
non-industrial connector set, and an SD card that fails in the field. Sending Ethernet and power up a
mast is straightforward; sending an SBC up a mast is not.

**D4 — Power and thermal.** The radio board carries its own regulator. An SBC's 40-pin header is a
convenience bus, not a power budget, and a radio board with a PA should not depend on it.

## 3. What the SBC is actually for — and this is the useful part

The operator's instinct that the SBC should run multi-WAN and that the base station should be
"a controller for the antenna tracker and for the radios" **is adopted**. It is a good separation of
duties:

| layer | lives on | why |
|---|---|---|
| radio link, framing, airtime, byte metering | base station MCU | real-time, close to the radio |
| antenna tracker control | base station MCU (or attached motor driver) | deterministic timing, position feedback |
| routing, NAT, firewall, DHCP | SBC | Linux, already required by `fips-exit` |
| multi-WAN policy | SBC | routing policy belongs where the routing table is |
| FIPS / exit node | SBC | `fips-exit` is Rust on Linux |

**The base station exposes its radios and tracker over Ethernet** — a control API, not a transparent
pass-through. That is the right boundary: the MCU owns what must be deterministic, the SBC owns what
needs a full network stack.

## 4. Ethernet on the base station is justified by distance, not by fashion

ADR-091 already requires an Ethernet edge for the extender role. Two distinct Ethernet reasons exist
and they should not be conflated:

- **Extender data port** (ADR-091): client traffic crosses the balloon. Required.
- **Control/radio-exposure port**: the SBC talks to the base station's radio API. **Only worth its
  PHY and magnetics when the run is long enough that USB is impractical** — a mast-mounted radio with
  the controller on the ground, or several controllers sharing one radio bank.

If the SBC and the radio board sit in the same enclosure, **USB-CDC is cheaper, simpler and gets the
same result**. The existing `esp32-bridge` is already a USB/UART bridge; adding Ethernet to it is a
change to working firmware that should be paid for by a real distance requirement, not added
speculatively.

## 5. Consequences

**Positive.** Either half is independently replaceable. RF layout rules stay intact. The SBC can be
chosen on network features (multi-WAN, VPN, storage) without constraining the radio design, and
upgraded later without touching it.

**Negative, accepted.** Two enclosures, two power feeds, one interconnecting cable, and a slightly
larger bill of materials. This is the price of D1–D4 and it is smaller than the cost of a single
combined failure.

**Rejected alternative — the shield form factor.** Explicitly rejected for D1–D4. If a future product
needs a single enclosure, the answer is a **carrier board** that accepts the SBC as a module with the
radio on its own keep-out island, not a shield that stacks the radio over the SBC's power stage. That
would be a separate record.

## 6. What would change this decision

- A product requirement for a **single sealed enclosure** at a price point where two boxes do not fit
  the market — would drive a carrier-board design, still with the RF island.
- A measured RF desense test showing a HAT-mounted radio is unaffected. That test does not exist and
  would have to be run before overriding D1.
- An SBC whose header can supply a genuinely industrial power budget *and* whose layout places the
  radio connector at the enclosure edge. Even then D2 (failure coupling) stands.
