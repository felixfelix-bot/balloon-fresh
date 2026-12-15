# Current-source placement constraints — bounded audit, not a PCB revision

## Follow-up: exact source population reconciliation

[Population milestone](population-milestone.md) reconciles the pinned PR819 source
against this unchanged PCB: 27 keep (including 8 mechanical-only holes), 20 change,
60 add, 2 remove. [Per-ref inventory](population-inventory.md) and
[pad/net/geometry JSON](population-reconciliation.json) enumerate every mapping and
unknown reservation. Run `reconcile.py` after the tests below to reproduce them.
This supersedes count-only population reasoning, not the current-board measurements
or image. Compact placement remains blocked; no board revision is included.

![Current PCB with proposed classification](keep-optional-remove-current.png)

## Provenance and reuse

Master inspected: `839129f0dcb65d49e2554894580f00cb7ac037be`.
PR815 OPEN `38871bb9279bb654ab22359a33db884b17a216af`; its
`docs/analysis/base-v2-pinmap-fix/board-mass-audit.md` and annotation script
are the predecessor, not replaced historical evidence. The audited v10 PCB is
byte-identical between that commit and current master (git diff empty).
PCB SHA256: `ea9d1bc28b601b5ef8adbd9bc01224315a6802f3e5c7e4f1940b80c70587a9b0`.

PR819 OPEN `8db04cace66df61421e4cc2ebe178e45dd67ff34` supplies the two-radio
**source-only** population; it does not supply a matching placed PCB.
Minimum netlist SHA256: `450fe35983d8d45ce5e7d8003c82757db8bd138b1a21489e76d3ca5bfcc21a4d`.
Its reported 99 components / 80 nets and eight shunt pad-map defects are historical
PR-head evidence, not a newly executed electrical gate here. Source removes U_C
and U_LORA1280; the old PCB has a different legacy extra-site reference U_E28.
This is not a one-to-one ECO. F33 TX, one LR2021 RX, MCU, power, GPS, storage and
release functions remain required. Do not equate v10's generic U2 value with verified
F33 package/pad semantics. PR817 OPEN `f9f8c9d71a82b48ec6b616c71bf7a957aecb7767`
records the unresolved wing joint; none of these branches was modified.

Unlike the earlier image, this annotation shows each face separately, actual pad
centres/tracks, and polygon courtyards (not bbox-area substitutes). All unspecified
parts default KEEP; energy storage and release are explicitly NOT optional.
J_PROG's connector implementation alone is optional; the programming function stays.
Red means proposed legacy-site omission, not an actual deletion or routable area saving.

## Executed geometry measurements (KiCad 9.0.9)

Outline polygon 5748.0 mm²; extrema 72.0 × 80.0 mm. Stroke-inclusive bounding box
72.1 × 80.1 mm in the earlier report is not the polygon dimension. Existing board:
4 layers, 1.6 mm. Counts F/B = 37/12 (49 total), not PR819's 99 source components.

| Face | courtyard polygon union clipped to outline | fraction | outline minus courtyards |
|---|---:|---:|---:|
| F | 2023.683 mm² | 35.21% | 3724.317 mm² |
| B | 1176.253 mm² | 20.46% | 4571.747 mm² |

These complement areas are NOT free placement area: holes, copper, antenna volumes,
access and source-only parts remain. Eight H/HW holes have no courtyard; their XY
positions are recorded in measurements.json, not silently counted as zero reservations.
Socket courtyards J_W1–4 total 268.1364 mm² before clipping, each 67.0341 mm².
Socket centres are (0,40), (36,80), (72,40), (36,0) mm; their courtyards protrude
0.495 mm beyond the outline. Through-hole and mating clearance bind both sides.
U_C polygon 317.628 mm²; U_E28 polygon 379.7271 mm². Their sum 697.3551 mm² is
neither a guaranteed outline saving nor a new mass reduction. The predecessor's
704.9 mm² box total was not polygon-union measurement.

### Observed cell envelopes, not qualified electrical keepouts

Bounds are (xmin,ymin)–(xmax,ymax), mm. Membership is explicit in JSON; these
are selected existing parts, not a proven complete net-connected circuit cell.

| Cell | bounds | span |
|---|---|---|
| storage + balancing | (33.257498,32.257498)–(55.544999,43.965) | 22.287501 × 11.707502 |
| harvester subset | (15.705,6.355)–(46.495,60.995) | 30.790 × 54.640 |
| regulator + selected caps | (9.045,41.595)–(50.845,57.905) | 41.800 × 16.310 |
| four release sites | (5.455,0.305)–(64.195,72.195) | 58.740 × 71.890 |

There are **zero explicit KiCad rule-area keepouts** in this board. This means
missing encoded constraints, NOT no RF/electrical constraints. Broad cell envelopes
reflect current dispersed placement and cannot be used as minimum pack sizes.

## Exact remaining constraints / next gate

1. Reconcile all 99 source components, pad signatures and endpoints against an actual
   candidate PCB; fix/qualify R_SH1–4 pads 3/4 and F33 mapping. Current legacy geometry
   cannot certify source population fit. No 50 × 60 mm fit is claimed.
2. Define vendor-grounded F33/LR2021 RF/antenna and MCU ground-return reservations,
   including opposite-face constraints. Encode them; zero rule areas is an evidence gap.
3. Derive complete regulator/harvester electrical cells from nets and vendor layout
   rules; keep switching loops/decoupling adjacent, preserve ground returns. The measured
   envelopes above are baseline extents only, not permission to move caps across faces.
4. Preserve wing sockets, mating access, tether/string load paths and through-hole
   clearance on both faces. Qualify wing geometry, fillet bite, insertion/peel forces,
   bending and vibration before any thinner board: 4-layer 0.8 mm is only a candidate.
5. Retain all storage/release circuitry pending energy, cold/ESR, pulse-current and
   independent cutoff qualification. SN74LVC1G123 retriggerability is not verified;
   fixed-power energy depletion does not establish actual discharge time. ADR162 is
   not safety clearance.
6. Only after these reservations are resolved, compare real single-/double-sided packs,
   with complete parts and endpoint parity, mechanical clearances and DRC. This audit
   changes no routing, thickness, components or legacy sources; no purchasing.

## Reproduction and verification

From repository root:

```
/usr/bin/python3 -m unittest discover -s docs/analysis/flight-placement -p 'test_*.py'
/usr/bin/python3 docs/analysis/flight-placement/measure.py
```

Executed: 4 tests passed (safety retention, omission list, nonrectangular polygon area,
empty courtyard handling); measurement command exited 0 and produced JSON + PNG.
Image inspected: title, per-face counts, measured totals and legend legible; minor
small-label crowding in lower-front cluster. Per-ref machine-readable geometry is in
JSON. No PCB DRC rerun claimed: PCB bytes are unchanged. Static editor cannot resolve
system pcbnew; execution uses /usr/bin/python3 where KiCad and Shapely are installed.
