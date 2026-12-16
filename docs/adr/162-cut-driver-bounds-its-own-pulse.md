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

1. **`U_CUT<n>` becomes LTC6993-1** (TimerBlox one-shot, AD LTC6993 Rev F, Table 2) in
   place of SN74LVC1G373. It **generates** a bounded pulse rather than passing one
   through, and it is the variant that **ignores further trigger edges until the pulse
   terminates** — which is what item 3 requires.

   **CORRECTION 2026-12-16 — this item previously named SN74LVC1G123, and that was wrong.**
   The 1G123 is, in TI's own words (SCES586E Rev E, Features), *"Retriggerable for Very Long
   Output Pulses, Up to 100% Duty Cycle"*. It therefore contradicted item 3 of this same
   list: a firmware retry loop or a re-pulsing reset held it at 100 % duty, which is the
   failure this ADR exists to close. The 1G123 was adopted here for its *"Glitch-Free
   Power-Up Reset"* and that property is retained by checking the replacement part's
   power-up behaviour, not by keeping a part that cannot meet the requirement.

   Two other verified non-retriggerable options exist and were rejected for stated reasons:
   **74HC221 / CD74HC221** (dual monostable, non-retriggerable, reset input) — rejected
   because it is a 16-pin part where one channel of a dual would be wasted, and its
   `tW = 0.7·R·C` form needs the same tolerance work; **LTC6993-3** (falling-edge) rejected
   only because the trigger is active-high. The LTC6993-1 is TSOT-23-6 / DFN-6, matching the
   existing `U_CUT` site pitch.
2. **Pulse width set by ONE resistor (`R_SET`)**, targeting the **219.94 ms** measured
   nominal, and **not** a firmware timer or an RC pair. The LTC6993 derives its width from
   an internal master oscillator divided by `N_DIV`, so the tolerance path is a single 1 %
   resistor rather than a resistor **and** a capacitor — and it removes the capacitor
   bias/ageing/leakage spread that made the RC estimate span 165–284 ms. Firmware can never
   *lengthen* it; on this part it cannot lengthen it by re-triggering either (item 3).
3. **Re-trigger must be non-retriggerable** for the cut path, so a firmware retry loop cannot
   extend the pulse. This is a datasheet-level property, satisfied by the part named in
   item 1: AD LTC6993 Rev F, Table 2 and Pin Functions — *"The LTC6993-1/LTC6993-3 will
   ignore additional trigger inputs until the output pulse has terminated."* Record the
   served revision with the layout.
4. **The arming gate stays required** (ADR-051 §2.5 item 1): a second, independent condition
   must be asserted for the monostable's trigger to be accepted, so no single GPIO event can
   fire a channel.
5. **`/CUT_FIRE` remains shared** and the decoder keeps one-hot serialisation — that part is
   correct and is not changed.

**Do NOT** implement the bound as a firmware deadline. Firmware cannot bound a hung MCU;
that is the entire premise.

## Why this is a v11 decision and not a v10 retrofit

The v10/v11 driver site has four `U_CUT<n>` positions already laid out for a SOT-23-6, and the
LTC6993-1 is a TSOT-23-6 / DFN-6 in that same 6-lead family, so the change is a part
substitution plus its programming network rather than a new site. **The two parts are NOT
pin-compatible, so the substitution is not drop-in:** the site's four nets must be re-mapped
to the LTC6993's pinout (`TRIG 1, GND 2, SET 3, DIV 4, V+ 5, OUT 6`, per its datasheet's Pin
Functions). It still requires routing the `SET`/`DIV` nodes, so it lands with the v11 layout — there is no v11 PCB yet (`connectivity/OPEN-ITEMS.md`:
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
- **`R_SET` / `N_DIV` / `DIV` ratio are not chosen here.** They depend on the served
  datasheet's own formula (`t_OUT = N_DIV · R_SET / 50 kΩ · 1 µs`) and its tolerance tables,
  which must be transcribed before layout, not guessed. The accuracy claim that motivated
  replacing an RC pair — one 1 % resistor instead of a resistor *and* a capacitor — is a
  datasheet-stated *typical* error (`<2.3 %` for `t_OUT > 512 µs`) and is **not** a guaranteed
  bound over the flight temperature range until the served revision's tables are read.
- **The trigger input has no external pull-down in the current schematic.** Measured on the
  exported netlist at `3bd0de21`: `/CUT_LATCH_OUT` reaches `U1.15` and the timer's `TRIG` pin
  and nothing else, while the only pull-down in that area (`R_FPD`, 100 kΩ) sits on the
  timer's **output**, `/CUT_FIRE`. If the MCU drives `TRIG` high-Z, the input is not held at a
  defined level. Any implementation of this ADR must add an explicit trigger pull-down and a
  test that asserts it, not rely on the MCU's boot state.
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
