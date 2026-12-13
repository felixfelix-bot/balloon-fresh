# ADR-162 — Site C control interface: I2C GPIO expander, four pins on PORTB

- **Status:** Proposed — a design decision made under standing authority, not yet accepted by a human
  and not yet implemented
- **Date:** 2026-12-13
- **Decides:** how the four Site C (`U_C`) control signals get an MCU endpoint
- **Supersedes:** nothing. ADR-145 proposed an expander but did not allocate pins or record the
  constraints below
- **Related:** ADR-119 (Site C exists), ADR-145 (GPIO-economy options), ADR-089 (MCU identity),
  ADR-148 (ADS1115s already on this bus)

## The problem, measured

`v11_flight.net` carries four Site C control nets with exactly one node each:

| net | only node | direction needed at the MCU |
|---|---|---|
| `/U_C_CS_N` | `U_C.6` | output |
| `/U_C_RESET_N` | `U_C.14` | output |
| `/U_C_BUSY` | `U_C.7` | input |
| `/U_C_IRQ` | `U_C.15` | input |

`netlist_pad_map.py` fails these as "control net … reaches no MCU". The earlier framing called them
deliberate stubs; the endpoint rule now treats a stub on a chip-select as a radio that cannot be
commanded, which is correct.

**This is not a wiring gap.** The v11 pin budget has **no unrestricted output GPIO left**:

- `IO3` → `/CUT_FIRE`, `IO42` → `/CUT_A0`, `IO45` → `/CUT_A1` (cut controls, already reserved)
- `IO0` → boot/download reservation
- `IO46` → input-only and strap-sensitive; cannot be a CS or RESET output
- `IO35/36/37` → unavailable (N8R8 octal PSRAM)

That was checked against `v11_pinmap.reg` after removing the three contradictory `UNASSIGNED` rows
that made the budget look larger than it is.

Any claim that "two pins are free" is quoting the **v10** budget.

## Decision

**Put all four Site C controls on a second MCP23017 I2C expander at address `0x20`, using PORTB
`GPB0..GPB3`, with CS/RESET as outputs and BUSY/IRQ as inputs.** No new MCU pin is spent; `/I2C_SCL`
and `/I2C_SDA` are already routed and already carry two ADS1115s.

### Why not the obvious pin choice

The MCP23017 datasheet (DS20001952) restricts **GPA7 and GPB7 to output-only**. An allocation that
parks a busy input on a port's bit 7 is a silent trap; this ADR uses `GPB0..GPB3` for exactly that
reason.

### Why not the alternatives

- **Free a cut GPIO.** The three cut controls are the safety path for wing release. Trading one for
  radio convenience is the wrong direction.
- **Share one RESET across sites.** ADR-145 listed it. It couples two radios' reset domains and makes
  a single fault reset both; it saves one pin and costs a debug session every time.
- **Decode CS.** A decoder still needs the pins it is trying to save, and it cannot carry the two
  inputs at all.
- **Move Site C off the board.** ADR-145 already makes Site C DNP on v10; deleting it would remove a
  radio role rather than solve its wiring.

## What this decision does NOT settle

Stated so nobody reads the allocation as a finished circuit:

1. **Bus address `0x20` is a candidate, not a verified allocation.** The bus currently carries
   `U6` (barometer — see the separate PS-strap finding, which makes its address `0x76`, not the
   `0x77` recorded) and two ADS1115s at `0x48`/`0x49`. `0x20` collides with none of those, but A0–A2
   strapping must be confirmed on the final bus list.
2. **BUSY/IRQ latency over I2C is unquantified.** Reading a busy flag over a shared 400 kHz bus is
   slower than a dedicated GPIO and can be delayed by the ADS1115 conversions sharing it. The
   firmware contract must state the maximum tolerated latency and a measurement must confirm it, or
   BUSY must move back to a real MCU pin.
3. **Power-on state.** An expander powers up with its pins as *inputs*. CS and RESET therefore need
   external bias (pull-up on both, active-low) so the radio is deselected and held in reset while the
   MCU is absent — the same rule this ADR already applies to the cut lines.
4. **The expander must be placed at schematic time**, beside `U_C`, per the escape-geometry note in
   the v11 design spec. Retrofitting it at layout is what ADR-145 warns against.
5. **No part is committed.** `MCP23017-E/SS` (`C506653`) is the candidate in the existing spec;
   stock, price and package choice are unverified.

## Consequences

- Site C remains **DNP and unwired** until a schematic change implements this. The endpoint gate
  keeps failing, correctly.
- Firmware gains an I2C expander driver and loses the assumption that `BUSY` is a GPIO.
- v11 gains one I2C device and four nets; the pin budget is unchanged.

## What would change this answer

A measured BUSY/IRQ latency requirement that the shared I2C bus cannot meet, or a demonstrated
reclaim of two genuinely unused LoRa1280 DIOs. Either retires this ADR in favour of direct GPIO.

## Reproduce

```bash
python3 tracker/hardware/netlist_pad_map.py \
  --netlist tracker/hardware/schematics/flight_board/v11_flight.net   # exit 1, 15 defects
grep -n 'U_C_CS_N\|U_C_BUSY\|U_C_IRQ\|U_C_RESET_N' \
  tracker/hardware/schematics/flight_board/build_flight_sch.py        # the four single-ended nets
```
