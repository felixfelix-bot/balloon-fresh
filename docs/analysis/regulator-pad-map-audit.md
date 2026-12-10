# U_REG pad map: the boards were never corrected

Measured 2026-12-10 against `github/master` `aa0bc975`, and re-measured 2026-12-11 at
`079be6f9` before this work was opened (the three board files are byte-identical between the
two commits). Tool: `pcbnew` 9.0.9, reading
`PAD.GetNetname()` from the footprint, not re-parsing the board text. Authoritative pin
functions: TI SLVSAM2E section 6 (TPS62160/61/62/63, DSG package), read from
<https://www.ti.com/lit/ds/symlink/tps62163.pdf>.

Scope: board pad→net association for `U_REG` only. This is not ERC, not DRC, not a
schematic comparison, and not a qualification. It says one thing: which net each datasheet
pin is on.

## 1. What the datasheet assigns

```
1 PGND   power ground
2 VIN    supply voltage
3 EN     enable (high = enabled)
4 AGND   analog ground
5 FB     feedback; fixed-output parts: tie to AGND (recommended for thermals)
6 VOS    output voltage sense, and the control-loop connection
7 SW     switch node -> inductor -> output capacitor
8 PG     power good, open drain
9 EP     exposed thermal pad -> AGND (DSG only)
```

For the fixed 5 V part (TPS62163) that becomes, in this project's net names:
`1 GND, 2 VIN_PROT, 3 REG_EN, 4 GND, 5 REG_FB (0R to GND), 6 +5V_PCBA, 7 REG_SW, 8 REG_PG, 9 GND`.

## 2. What the boards actually carry

`base_station_routed_final.kicad_pcb` and `base_station_dual_lr2021_62x50.kicad_pcb`:

```
measured   1 VIN_GS_PROT  2 GND  3 REG_SW  4 GND  5 +5V_PCBA  6 GND  7 REG_EN  8 REG_PG  9 GND
datasheet  1 GND          2 VIN  3 EN      4 GND  5 FB        6 VOS  7 SW     8 PG     9 GND
wrong      1, 2, 3, 5, 6, 7
```

`tracker/hardware/base_station/base_station_v1_placed_v2.kicad_pcb` (the ADR-147 artifact of
record) carries the same map plus `4 REG_FB`, and its footprint value is still **TPS62162**,
the fixed **3.3 V** part, with `R_FB1` 100k / `R_FB2` 22.6k still fitted.

## 3. Why this matters, stated without overclaiming

The 9–18 V input sits on **PGND**, the device's power ground. Ground sits on **VIN**. That is
an input-to-ground assignment on the copper, not a routing mistake: no track was misdrawn,
the pad was labelled wrong in the placement. DRC cannot see it, because DRC models the copper
that exists, not the pin function it should have reached. Nothing here claims a proven
internal short or a damage mechanism; a board with this map is simply not a working buck and
must not be powered or ordered.

The same class of defect was already caught once in the *source*, and PR #801 plus
`test_regulator_pinmap_v2.py` closed it there. Those checks read a generator AST and a
netlist. Neither opens a board.

## 4. Why the ADR-158 fix did not catch it

Commit `426f0a7f` ("U_REG is the fixed 5V TPS62163, divider removed") changed the footprint
value to `TPS62163DSGR`, deleted `R_FB1`/`R_FB2`, swept the orphaned stubs and poured GND. Its
own message says the board is `NOT READY` for DRC reasons. It did **not** reassign any pad.
The board therefore reads "corrected" by part number while keeping the pre-correction map —
the most dangerous form, because a reader checks the part and moves on. ADR-159 section 12
reports `pad4 net = GND` as the only residue; that is true and incomplete: pads 1, 2, 3, 5, 6
and 7 are also wrong on that board, and pad 4's `GND` is the wrong **pin** carrying the right
net.

## 5. What was added

- `tracker/hardware/regulator_pad_map.py` — audits `U_REG` pad→net with pcbnew against the
  transcribed table. Exit 0 compliant-or-exactly-ledgered, 1 defect or stale ledger entry,
  2 cannot run. Never passes by absence.
- `tracker/hardware/regulator_pad_map_ledger.json` — the three defective boards with their
  measured maps and why they are not repairable in this change. Printed as `KNOWN` every run;
  an entry becomes a **failure** the moment its board stops showing that exact defect, so the
  ledger can only shrink by repair.
- `tests/test_regulator_pad_map.py` — twelve controls: PASS on the correct map, FAIL on the
  pre-correction map, ledgered PASS, stale-record FAIL, stale-entry FAIL, missing-board
  REFUSE, no-U_REG n/a, the real boards still defective, the shipped ledger exact, the
  commit gate's board list in step with the audit's, and two behavioural controls that run a
  real `git commit` in a scratch repo: a repair that keeps its ledger entry is REFUSED (C11)
  and the same repair with the entry deleted is ACCEPTED (C12).
- CI: a blocking step beside the existing source-level pin-map step.
- Pre-commit: `scripts/git-hooks/pre-commit-regulator-boards.py`, called from the active
  `.githooks/pre-commit` before the `SKIP_FAB_GUARD` return. It reads the STAGED copies and
  runs two passes: `--no-ledger`, so a staged defect cannot inherit the historical
  suppression, and with the ledger, so a repaired board fails on its now-stale entry until
  the entry is deleted in the same commit.

## 6. Measured results

```
/usr/bin/python3 -m pytest tests/test_regulator_pad_map.py -q     ->  12 passed
/usr/bin/python3 tracker/hardware/regulator_pad_map.py --all --no-ledger  -> exit 1, 3 boards FAIL
/usr/bin/python3 tracker/hardware/regulator_pad_map.py --all              -> exit 0, 3 boards KNOWN
/usr/bin/python3 tracker/hardware/regulator_pad_map.py /nonexistent       -> exit 2 REFUSED
```

## 7. Still pending

The boards are **not repaired** and **not order-ready**. Repairing them is a board change, not
a check: reassigning pads on `base_station_routed_final` invalidates the surrounding copper,
and pad 4's route to the GND rail is already blocked by `REG_SW` between two same-net pads at
0.5 mm pitch (ADR-159 §12), which points at a land-pattern change rather than a track. The
base station still needs the schematic-first regeneration ADR-114 intends. Physical
qualification is separate again. No purchase, upload or power-up is authorised by this work.
