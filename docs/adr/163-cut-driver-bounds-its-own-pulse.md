# ADR-163 — the cut driver must bound its own pulse width in hardware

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

**Replace the transparent latch with a non-retriggerable monostable whose pulse width is set
by an RC, and gate its trigger behind an explicit arming condition.** Specifically:

1. **`U_CUT<n>` becomes LTC6993-1** (SOT-23-6 TSOT-23, LTC6993-1/LTC6993-3 Rev F) in place of
   SN74LVC1G373. Non-retriggering is a **device guarantee**, not a workaround: Rev F Table 2
   (printed p14) assigns `RETRIGGER = No` to the `-1`, and p14 states *"Subsequent rising edges
   on TRIG have no affect until the completion of the one shot"*. Compare: the SN74LVC1G123
   originally named here is rated *"Retriggerable for Very Long Output Pulses, Up to 100% Duty
   Cycle"* (TI SCES586E Rev E), which fails this ADR's own point 3.

   **CORRECTION 2026-12-16:** the first draft of this record named SN74LVC1G123 in point 1 and
   required non-retriggering in point 3. Those cannot both hold — the part is retriggerable.
   Point 3 is the requirement; point 1 was the error. Evidence:
   `docs/analysis/V11-MONOSTABLE-NONRETRIGGERABLE.md`.
2. **Pulse width is set on the part, not by firmware.** `NDIV` (DIVCODE) and a single `R_SET`
   set `tOUT`. DIVCODE 5/NDIV 32768 with `R_SET = 336 kΩ` gives **220.201 ms** nominal and
   **212.53 – 227.94 ms** worst case using the published **±3.0 %** over-temperature width
   accuracy (p4, NDIV ≥ 512) plus **±0.5 %** resistor tolerance. The firmware can shorten the
   pulse by asserting `TRIG` again only after it terminates; it can never extend it.
3. **Only one of eight DIVCODE settings reaches 220 ms.** DIVCODE 6 reads like the
   long-pulse choice ("262.1 ms to 4.194 s") but its **262.1 ms is a minimum**; at
   `R_SET = 336 kΩ` it yields **1761.6 ms = 22.2 J**, more than the entire 16.35 J usable
   bank. Record the DIVCODE in the BOM row, not just the part number.
4. **The arming gate stays required** (ADR-051 §2.5 item 1): a second, independent condition
   must be asserted for the trigger to be accepted, so no single GPIO event can fire a channel.
5. **`/CUT_FIRE` remains shared** and the decoder keeps one-hot serialisation — that part is
   correct and is not changed.

**Do NOT** implement the bound as a firmware deadline. Firmware cannot bound a hung MCU;
that is the entire premise.

## Why this is a v11 decision and not a v10 retrofit

The v10/v11 driver site has four `U_CUT<n>` positions already laid out for a SOT-23-6. The
LTC6993-1 is available in **TSOT-23-6**, the same 6-lead body, so this is a part substitution
plus a divider-programming strapping and one `R_SET` per channel rather than a new site.
**Verify the exact land pattern from the vendor drawing before layout** — "both are SOT-23-6"
is a body-size statement, not a land-pattern match, and this project has already been bitten
by assuming a 2512-class body implied a compatible land (the R_SH Kelvin shunt). The pin
functions are **not** interchangeable either: the LTC6993 pinout is
`TRIG 1, GND 2, SET 3, DIV 4, V+ 5, OUT 6`, whereas the `U_CUT` site's four nets were laid out
for the SN74LVC1G373's `LE/D/Q/~OE` arrangement. Every one of those nets has to be re-mapped,
so this is a re-wire of the site, not a drop-in. It also
requires routing the programming strapping and `R_SET` nodes, so it lands with the v11 layout —
there is no v11 PCB yet (`connectivity/OPEN-ITEMS.md`: *"THERE IS NO v11 BOARD"*), which makes
this the cheapest possible moment to take it.

## What is still unproven after this ADR — including LTC6993-1's own hazards

**`safety_closure` remains OPEN.** The part fixes retriggering; it does not close the item.

- **A programmed DIVCODE can move mid-pulse** (Rev F p15). A strapping fault that changes
  NDIV while `Q` is high re-times the pulse to the new divider. DIVCODE 6 at `R_SET = 336 kΩ`
  is **1761.6 ms**, i.e. 22.2 J — more than the whole bank.
- **`I_SET < 500 nA` runs the output indefinitely** (p10). Two parallel 672 kΩ legs bound a
  single open leg to 440.4 ms, but **both legs open is unbounded**, and that case needs the
  arming gate of ADR-051 §2.5.1 which v11 still does not have.
- **Re-fire is bounded per edge, not in aggregate.** Each accepted edge produces one bounded
  pulse; nothing in this part limits how many pulses a driver can request.
- **74HC221-class alternatives were NOT verified.** Every nexperia/TI PDF endpoint returned
  HTML from this host. If cost rejects the LTC6993-1, that is the next part to fetch — do not
  assume it works.

### Also unproven, independent of the part choice

- **Fired-channel memory is still firmware-only.** The monostable bounds *one* pulse; the
  persistent NVS "fired" flag of ADR-051 §2.5 item 1 is unchanged and unenforced by hardware.
  A second commanded pulse after the first completes will fire again.
- **No brownout/supervisor protection**, per `firmware_contract.not_proven_by_hardware`.
- **The 100 k gate pull-down remains below the 10 k recommendation** — latch `IOZ` max 5 µA
  across 100 k is 0.5 V against a 0.65 V `Vgs(th)` minimum, i.e. **0.15 V of margin**. Still
  an open change, still not silently tightened.
- **`R_SET` / `N_DIV` (DIVCODE) are not implemented in the schematic.** The values in Decision
  item 2 (`DIVCODE 5`, `R_SET = 336 kΩ`) are a datasheet computation, not a placed component.
  The site still carries the `SN74LVC1G123` provision as a partial mitigation, and the
  substitution has not been made in `build_v11_cut.py`.
- **The timer's TRIGGER input had no external bias in the built schematic, and that is a
  separate defect from the part choice.** Measured on the exported netlist at `3bd0de21`:
  `/CUT_LATCH_OUT` reached `U1.15` and `U_MONO.2` and nothing else, while the only pull-down
  in that area (`R_FPD`, 100 kΩ) sat on the timer's **output** net `/CUT_FIRE`. With the MCU
  high-Z — reset, deep sleep, GPIO fault, before firmware configures the pad — the trigger
  level is undefined, which on a retriggerable part is exactly the toggling case noise drives.
  Fixed by `R_TRIGPD` (100 kΩ to GND) in the same work as this record; the adequacy of that
  value against the selected part's input leakage is still `TODO(unverified)`.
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
