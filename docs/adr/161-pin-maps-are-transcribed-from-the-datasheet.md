# ADR-161 — Component pin maps are transcribed from the datasheet, never counted around the package

- **Status:** accepted (engineering rule; no operator input needed)
- **Date:** 2026-12-10
- **Resolves:** the v2 regulator pin-map defect that ADR-158 identified but did not close
- **Relates:** ADR-158 (regulator is the fixed 5 V TPS62163), ADR-160 (axis feedback), ADR-120 (routing before sign-off is a defect)
- **Evidence:** `tracker/hardware/base_station/test_regulator_pinmap_v2.py` (6 tests, RED/GREEN captured)

---

## 1. The defect, and why it survived review

The v2 netlist generator assigned the TPS62163's nine pads like this:

| pad | generator said | manufacturer says |
|---|---|---|
| 1 | `VIN_PROT` | **PGND** |
| 2 | `GND` | **VIN** |
| 4 | `REG_FB` | **AGND** |
| 5 | `REG_SW` | **FB** |
| 7 | `GND` | **SW** |

Pad 1 is power ground, not VIN. This is an unsafe pin assignment, but source inspection does not establish a guaranteed internal short or damage mechanism. Pad 6 `VOS` (output sense) was already correct and did not change. The origin of the erroneous assignment is not established by this review.

**The defect escaped through a coverage gap.** `test_regulator_pinmap.py` has the correct TI mapping for `gen_base_station_netlist.py` and `base_station_v1.net`. It never exercised the v2 generator or v2 netlist. The legacy expectation does not need correction.

## 2. What was also wrong: the committed artefact

The repo ships `base_station_v2.net` as a build artefact. After the generator was corrected, **the committed netlist still contained the old wrong pin map**, because nothing compared the shipped file to its generator. It was regenerated, and a test now pins it.

A generator being correct says nothing about the artefact in the tree. Both are now checked.

## 3. The rule

**A component's pad-to-net map comes from the datasheet's pin-function table for the exact package variant.** It is transcribed, quoted with its section number, and reviewed against the source — never inferred from pad numbering order, symmetry, a reference design's schematic, or another part in the same family.

Specifically:

- **Package variant matters.** The TPS62160 family exists in DSG (WSON-8 with exposed pad) and DGK (8-pin without). Pin 9 exists only on DSG. A map for the wrong variant is wrong even if every named pin matches.
- **"Typical application" figures are not pin tables.** A reference circuit shows a net at a node; it does not establish that pad N is that node.
- **Sibling parts differ in function, not just value.** TPS62160 is adjustable, TPS62162 is fixed 3.3 V, TPS62163 is fixed 5.0 V. FB means something different on each.

## 4. What the gate must be able to do

Every pin-map regression must demonstrate all three:

1. **PASS** on a correct map.
2. **FAIL** on the specific historical defect — not on some other error.
3. **Refuse to be vacuous.** If the netlist parser extracts no nodes, that is a failure, not a pass. The first version of this gate's netlist test used a regex that matched nothing and compared `{}` to an expectation; it was red for the wrong reason and would have gone green the moment the comparison was loosened.

The initial emitted-netlist RED was a harness SyntaxError, not evidence that the electrical defect was detected. The corrected six-test suite is rerun against isolated copies of the old generator and old netlist; the live sources are never reverted for this control. Reproduction and measured results are recorded in `docs/analysis/REGULATOR-V2-PINMAP-VERIFICATION.md`.

## 5. Consequences

- Any new or corrected component in a generator needs its own transcribed map and a named negative control. A single generic "pin map" test that compares generated output to the generator's own table proves only self-consistency.
- Preserve the correct legacy tests and cover each generator/artifact version explicitly. Passing v1 tests do not establish v2 correctness.
- A committed build artefact is part of the contract. If it can be regenerated, it must be regenerated, and something must compare it to what the generator now produces.

## 6. What this does not do

This PR repairs the **source and artefact** mapping, pending review and merge. Actual staged-index pre-commit enforcement is still missing; CI is not a substitute. It does **not**:

- verify that any PCB carries this pin map — that is a separate board-level comparison against the netlist;
- run DRC, ERC or any fabrication check;
- establish that the populated board regulates correctly, is thermally adequate at the permitted load, or survives a fault. Those are bench measurements and remain pending.

The base station board is **not** orderable on the strength of this record.
