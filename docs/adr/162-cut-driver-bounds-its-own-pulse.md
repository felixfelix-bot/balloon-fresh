# ADR-162 — the cut driver must bound its own pulse width in hardware

**Status:** PROPOSED for v11. Supersedes the *drive shape* of ADR-051 §2.5 item 1 (its
intent is upheld, its implementation is not) and resolves the recorded gap in
`tracker/hardware/v11_cut_channels.json` → `serialisation.firmware_contract`.

**Date:** 2026-12-13. Baseline: `origin/master` `71cda351`.

## The defect, stated exactly

`v11_cut_channels.json` already records it, in its own words:

> *"the maximum on-time: nothing in this schematic terminates a pulse. A hung MCU with
> `/CUT_FIRE` held high leaves exactly one channel energised indefinitely."*

That is not a hypothetical. The built circuit makes it structural:

| pin | net | consequence |
|---|---|---|
| `U_CUT<n>.1` LE | `+3V3` | latch is **transparent** — Q follows D continuously |
| `U_CUT<n>.3` D | `/CUT_FIRE` | one shared net for all four channels |
| `U_CUT<n>.6` ~OE | `/CUT_OE<n>` ← `U_DEC.Y<n>` | decoder selects **which** channel, never **how long** |

So the on-time is exactly the time `/CUT_FIRE` stays high. There is no capacitor, no
monostable, no watchdog, no arming gate. If the MCU hangs, resets with the pin latched, or
a strap holds that pad high, one nichrome channel stays energised until the bank dies.

**ADR-051 §2.5 item 1 required the opposite:**

> *"The drive must be a LATCHED one-shot. … plus a hardware series gate that requires an
> explicit arming sequence, so that no single event — reset, retry or software defect — can
> fire a channel twice."*

The circuit implements the decoder serialisation (ADR-051 §2.5 item 3, correctly — see
below) and not the one-shot. Two of the three protections in that paragraph are absent.

## Why the current design does NOT already cover it

The record argues the 3-state output is *"STRONGER than a stored one-shot, because there is
no stored level that can re-fire a channel when the address returns."* That argument is
correct about **re-fire on address change** and it is preserved here — but it answers a
different question. Serialisation protects against *two channels at once*. It says nothing
about *one channel forever*. A hung `/CUT_FIRE` defeats it completely, because the address
never moves.

## The measured exposure

All values below are recomputed by `tracker/hardware/test_v11_cut_channels.py` from the
component values in `v11_cut_channels.json`; none is transcribed from prose.

| quantity | value | basis |
|---|---|---|
| loop resistance | **2.318 Ω** | `R_heater 2.17 + R_SH 0.100 + RDS(on) 0.048` |
| cut current | **2.3296 A** | `5.4 V / 2.318 Ω` |
| shunt dissipation | **0.5426 W** | `I²R` on the 0.1 Ω |
| loop power | **12.579 W** | heater 11.776 + shunt 0.543 + FET 0.261 |
| nominal pulse | **219.94 ms** | 2.59 J into the wire **with** shunt and FET in the loop |
| bank energy drawn | **2.767 J** | `12.579 W × 0.220 s` |

At 12.579 W, a **stuck** channel does not merely overheat a wire. It drains the bank that
ADR-047 §2.1 says the cut must work from *with the converter dead*:

- usable bank energy per `docs/analysis/wing-jettison.md` §3.4: **16.63 J**
- **one stuck channel consumes the entire usable bank in 16.63 / 12.579 = 1.32 s**

So the failure is not "a long pulse". It is "the balloon loses all four cut channels' energy
1.3 seconds after a hang, and the wire is still powered while it happens." Cutting is
irreversible per ADR-051 §2.5, which makes an uncontrolled cut the worst outcome on the list:
the balloon separates at whatever altitude it happens to be at.

The shunt is also outside its rating for the whole duration (0.5426 W nominal against a
1 W part is 54 %; at the conditionally-estimated 9.28 V cold open-circuit fault the same loop
gives **1.603 W**, 160 % of rating — see the separate shunt workstream).

## Decision

**Replace the transparent latch with a monostable whose pulse width is set by an RC, and
gate its trigger behind an explicit arming condition.** Specifically:

1. **`U_CUT<n>` becomes SN74LVC1G123** (DCU/VSSOP-8 monostable, TI SCES586E) in place of
   SN74LVC1G373. The record already nominates this part for its
   *"Glitch-Free Power-Up Reset on Outputs"*; this ADR adopts it for the primary reason that
   it **generates** a bounded pulse rather than passing one through.
2. **Pulse width from `R_EXT`/`C_EXT`**, targeting the **219.94 ms** measured nominal, and
   **not** a firmware timer. A monostable's width is set by passive components; firmware can
   only *shorter* it by re-triggering, never longer. That is the property the current design
   lacks.
3. **Re-trigger must be non-retriggerable** for the cut path, so a firmware retry loop cannot
   extend the pulse. This is a datasheet-level part choice, not a wiring preference: verify
   against SCES586E before layout, and record the served section.
4. **The arming gate stays required** (ADR-051 §2.5 item 1): a second, independent condition
   must be asserted for the monostable's trigger to be accepted, so no single GPIO event can
   fire a channel.
5. **`/CUT_FIRE` remains shared** and the decoder keeps one-hot serialisation — that part is
   correct and is not changed.

**Do NOT** implement the bound as a firmware deadline. Firmware cannot bound a hung MCU;
that is the entire premise.

## Why this is a v11 decision and not a v10 retrofit

The v10/v11 driver site has four `U_CUT<n>` positions already laid out for a SOT-23-6, and
SN74LVC1G123 is the same DBV/DCU footprint family, so the change is a part substitution plus
two passives per channel rather than a new site. It still requires routing the `R_EXT`/`C_EXT`
nodes, so it lands with the v11 layout — there is no v11 PCB yet (`connectivity/OPEN-ITEMS.md`:
*"THERE IS NO v11 BOARD"*), which makes this the cheapest possible moment to take it.

## What is still unproven after this ADR

Recorded so nobody reads the decision as a qualification:

- **Fired-channel memory is still firmware-only.** The monostable bounds *one* pulse; the
  persistent NVS "fired" flag of ADR-051 §2.5 item 1 is unchanged and unenforced by hardware.
  A second commanded pulse after the first completes will fire again.
- **No brownout/supervisor protection**, per `firmware_contract.not_proven_by_hardware`.
- **The 100 k gate pull-down remains below the 10 k recommendation** — latch `IOZ` max 5 µA
  across 100 k is 0.5 V against a 0.65 V `Vgs(th)` minimum, i.e. **0.15 V of margin**. Still
  an open change, still not silently tightened.
- **`R_EXT`/`C_EXT` values are not chosen here.** They depend on the served monostable
  datasheet's own formula and tolerance, which must be transcribed before layout, not guessed.
- **Energy per cut (2.59 J) and the 9.28 V fault case remain `TODO(unverified)`** in
  `docs/analysis/wing-jettison.md` §3.2. The pulse target inherits that uncertainty.

## Reproduce

```bash
# the defect: LE is tied to the rail, so nothing bounds the pulse
grep -n "U_CUT1.1" tracker/hardware/connectivity/v11_pinmap.reg
# -> U_CUT1.1  +3V3  # LE tied HIGH: transparent latch, no stored state

# the numbers
/usr/bin/python3 -m pytest tracker/hardware/test_v11_cut_channels.py -q

# the record's own admission
/usr/bin/python3 -c "import json;d=json.load(open('tracker/hardware/v11_cut_channels.json'));\
print(d['serialisation']['firmware_contract']['not_proven_by_hardware'][0])"
```

## What would change this decision

- A **measured** demonstration that the ESP32-S3 cannot hang with a GPIO latched high. None
  exists; a hang is the normal failure mode of any MCU.
- A part that bounds the pulse, survives a stuck input, and is already in the project BOM at
  lower cost — none identified.
- Operator decision that a stuck cut is an acceptable outcome. It has not been made, and
  ADR-051 §2.5 makes cutting irreversible, so it should not be assumed.
