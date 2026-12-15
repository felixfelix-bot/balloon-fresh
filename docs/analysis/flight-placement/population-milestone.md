# Minimum-relay population reconciliation — bounded milestone

## Pinned evidence and verdict

PR828 baseline `b1412f0dabba56336a3a7ed15e513f310f7cd0c4`; PR819 head verified
`8db04cace66df61421e4cc2ebe178e45dd67ff34`. Remote master verified
`839129f0dcb65d49e2554894580f00cb7ac037be` (local `master` is older; not used).
The v10 PCB and minimum-relay netlist SHA256 remain those recorded in README.
The script reads the netlist and custom libraries directly from that pinned Git object,
not another worktree. Standard libraries are the installed KiCad 9.0.9 libraries;
every loaded footprint has its own path and SHA256 in the JSON.

**Population enumerated, compact placement still BLOCKED.** The 109-row union has:

| Proposed action | Rows | Meaning |
|---|---:|---|
| Keep | 27 | 19 same-ref value/footprint/net-signature matches + 8 mechanical-only holes |
| Change | 20 | same-ref candidates with changed value, library identity or connected pad nets |
| Add | 60 | actual source-only components, individually enumerated |
| Remove | 2 | U_C and U_E28 legacy extra radio sites only |

39 references occur in both artifacts; there are 10 PCB-only and 60 source-only
references, not 50 additions obtained by subtracting population counts. The proposed
inventory is **99 source parts + 8 preserved mechanical footprints = 107**, before
any qualification-driven component changes. No count reduction is a mass estimate.
`population-inventory.md` contains every ref; `population-reconciliation.json` contains
both values, library identities, numbered copper pad sets, pad/net signatures, source
pin functions, source geometry and unresolved reservations. No unmatched reference is
silently mapped: 60 source-only rows have no PCB mapping; 8 mechanical rows and the
2 retired radios have no source mapping. Unknown PCB-only refs would be `unmatched`,
not automatically deleted.

## Identity/function findings that prevent a count-only ECO

- **U2 is the F33 TX candidate**, corroborated by the F33 footprint identity and the
  connected SPI2/F33 pin-number signature, not its meaningless old value `U2`.
  The source uses the v9 library namespace; v10 PCB uses v10. Both measured courtyard
  areas agree, but this is not supplier pad-function or land-pattern qualification.
- **U3 is the retained LR2021 RX candidate**, not U_C. Its source pin 13 no longer
  carries the old `/VTCXO_VNTC` net. U_C is absent; U_E28 is absent. Neither is
  renamed to a new source component. U_LORA1280 occurs in neither compared population.
- **U_CUT1–4 are not unchanged release drivers.** Old placeholders connect pin 1 to
  VSCAP, pin 2 to GND and pin 3 to wing cut-sense. Source SN74LVC1G373 latches use
  pin 1 LE at +3V3, pin 2 GND, pin 3 D at CUT_FIRE, pin 4 Q at CUT_LATn,
  pin 5 VCC at +3V3 and pin 6 OE at CUT_OEn. Same SOT-23-6 outline is not equivalence.
  Q_CUT1–4, J_HT1–4, shunts and surrounding sensing/control parts must be added.
  This source uses latches, not a verified monostable safety timeout.
- **J_W1–4 geometry stays reserved**, but source omits the old pin-3 CUT_SENSE nets.
  Source/PCB wing library namespace case also differs. Do not remove wing structures
  or pretend the electrical endpoint change is merely a reference-label edit.
- U1 retires the six E28 control connections and gains CUT_A0, CUT_A1 and CUT_FIRE.
  R_DIV1/2 change from 1M/1M to 2.2M/620k and SCAP_ADC becomes SCAP_DIV.
  C_CAP1/2 remain two 3.3F 2.7V source parts: old generic labels are not deletion evidence.
- U5 GPS, U6 sensor, U7 regulator and U_HUB_CVT have generic PCB labels resolved only
  to source *intent*. U_HUB_CVT remains explicitly `part TODO(unverified)` in source.

## Quantified reservations — known library geometry is NOT a qualified fit

All 99 source footprints resolve and carry a courtyard. Their **sum**, not union,
not board area, is **2912.680432 mm²**. The 60 additions sum to **379.1114 mm²**.
These are catalogue/local footprint envelopes, not proof of fit, weight or legal
placement. They omit access, RF volume, switching-cell adjacency and routing.

| Unresolved class | Count | Measured provisional envelope | Required before compaction |
|---|---:|---|---|
| R_SH1–4 Kelvin shunts | 4 | each 7.65 × 3.85 mm bbox; 29.4525 mm² courtyard | source uses pins 1–4, selected 2512 only has 1–2: **8 missing connected pads**. Select qualified four-terminal part/land pattern; final area unknown, not zero |
| U_HUB_CVT placeholder | 1 | 4.19 × 4.19 mm bbox; polygon 15.3301 mm² | qualify actual harvester/power implementation, support circuit and loop reservation; final area unknown |
| U2 F33 / U3 LR2021 | 2 | 39.59 × 21.59 / 20.40 × 15.57 mm bboxes; polygons 854.7481 / 317.628 mm² | exact supplier land pattern, antenna/RF/ground and opposite-face clearances; extra area unknown |
| J_W1–4 | 4 | each 6.99 × 9.59 mm bbox; polygon 67.0341 mm² | retain existing seats, insertion/mating/load paths and through-board exclusions, not just library bbox |
| H1–4, HW1–4 | 8 | no courtyard; existing 2.5 mm NPTH holes and XY recorded in measurements.json | preserve current geometry; string/tether load paths and both-face clearance require explicit reservations |

Thus **11 source refs** have named unresolved footprint/mechanical reservation issues,
plus **8 mechanical-only refs** lacking courtyard reservations. Within the 11 are
**5 unusable/unqualified part selections** (four shunts + one converter), and two
radio qualification tasks. The JSON deliberately reports total qualified reservation
area as `null`: no defensible numeric allowance exists for these unknowns. Keep the
measured provisional envelopes; never treat them as sufficient or shrink them away.

Additionally, global cell/keepout work remains unquantified: release current paths and
latch/MOSFET qualification; harvester/regulator vendor layout; MCU ground-return and
RF access; GPS antenna access; storage ESR/pulse/current/cold qualification; programming
access. Existing board has zero explicit rule-area keepouts, not zero constraints.
No reduction of storage, wing, tether or release requirements is authorized.

## Executed bounded verification / next gate

```
/usr/bin/python3 -m unittest discover -s docs/analysis/flight-placement -p 'test_*.py'
/usr/bin/python3 docs/analysis/flight-placement/reconcile.py
```

10 tests pass (exit 0), including same-ref changed-pad-net negative control, mechanical
retention, unknown-PCB-ref fail-closed classification, no invented radio alias, strict
parser and pinned 99-part/4-pin-shunt source check. Inventory generation exits 0;
that means analysis completed, **not placement PASS**. Repeated generation is byte-stable
under the same libraries. Board bytes are unchanged. No routing, DRC, thickness change,
board generation or fit claim is made; prior image remains explicitly current-state.

Next: qualify the five part selections and the radio/mechanical/access reservations,
then compare complete single-/double-sided placements with pad-function parity and
unchanged storage/mechanical constraints. Do not start a 50×60 mm packing claim from
this nominal area sum.
