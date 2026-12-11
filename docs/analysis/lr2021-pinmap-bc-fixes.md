# Base-station v2 netlist: A (LoRa2021 pin map), B (phantom pad 43), C (unresolvable LoRa2021 library)

Method: `/usr/bin/python3` (3.12, KiCad 9.0.9 bindings) on worktree
`balloon-lr2021-pinmap-fix`, HEAD `7ead1e2e` = `origin/master`, 0 ahead / 0 behind.

## A — the LoRa2021 pin map was invented, and it grounded MISO

Authority: **NiceRF `LoRa2021` Module Datasheet V1.3, §7 "Pin definition", page 6**
(`docs/assets/lr2021/LoRa2021-Module-Datasheet-V1.3.pdf`). Verbatim table:

| pad | vendor name | pad | vendor name |
|---|---|---|---|
| 1 | VCC | 10 | ANT2.4 / S_ANTA |
| 2, 8, 11, 12, 18 | GND | 13 | VTCXO (may power an external TCXO) |
| 3 | MISO (SPI data output) | 14 | RST (input) |
| 4 | MOSI (SPI data input) | 15 | DIO9 |
| 5 | SCK | 16 | DIO8 |
| 6 | NSS | 17 | DIO7 |
| 7 | BUSY | 9 | ANTA (sub-GHz) |

**Module identity, not name similarity.** The near-named `LoRa2021F33-2G4` ships a *different*
pin table at 3.93 mm pitch; the base station uses the bare 18-pad cast module at 1.29 mm pitch.
Confirmed by opening the placed board with pcbnew 9.0.9
(`docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb`), whose `U_LR1`/
`U_LR2` pads already carry vendor-correct nets (`3 → SPI_MISO`, `15 → LR*_DIO9`, `14 → LR*_RST`,
GND on 2/8/11/12/18).

Was, in `gen_base_station_netlist_v2.py`:

| pad | generator said | vendor says |
|---|---|---|
| 3 | `GND` | **MISO** |
| 4 | `SPI*_SCK` | MOSI |
| 5 | `SPI*_MOSI` | SCK |
| 6 | `SPI*_MISO` | NSS (CS) |
| 7 | `LR*_CS_N` | BUSY |
| 8 | `LR*_IRQ` | **GND** |
| 11 | `LR*_BUSY` | **GND** |
| 12 | `LR*_RESET_N` | **GND** |
| 14, 15 | not emitted | RST, DIO9 |

So the netlist **grounded MISO** and drove SPI and control onto four real ground pads, and the
SPI signals were shifted one pad each. Nothing electrical was right except VCC.

Now emitted per radio: `1=+3V3_LR`; `2/8/11/12/18=GND`; `3=MISO`; `4=MOSI`; `5=SCK`; `6=NSS`;
`7=BUSY`; `14=RST`; `15=DIO9=IRQ`. Deliberately left open and stated: `9/10` antenna ports
(ADR-137 — the antenna attaches at the module; no carrier RF copper), `13 VTCXO` (an *output*,
nothing here consumes it), `16/17 DIO8/DIO7` (unused). DIO9 is the IRQ pad the existing RP2040
firmware already configures (`SET_DIO_FUNCTION`, e.g. `firmware/rp2040/src/lora_868_rx.cpp`).

Regression, written first and watched RED 6/6:
`tests/test_base_station_v2_lr2021.py` — an oracle transcribed from the table above, **not**
importing generator constants, asserting every node of both radios for the committed netlist
*and* a freshly generated one, plus four fault injections (grounded MISO, F33 identity swap,
missing node, duplicate node).

## B — `ETH_REFCLK` on `U_MCU` pad 43

Was: `gen_base_station_netlist_v2.py` emitted `("43", "ETH_REFCLK")` on a module whose
numbered pads stop at 41, so `base_station_v2.net` carried a one-node net on a pad that
does not exist. Two prose lines asserted S3-native RMII, a premise ADR-159 §5 retracts.

Fix: the pad line is removed, not replaced. Both the module docstring and the generator's
"NOT emitted on purpose" report now say only that no Ethernet hardware is selected.

Regression, added first and watched RED:
`tests/test_base_station_v2_lr2021.py::test_no_phantom_ethernet_clock[committed|generated]`
— asserts `ETH_REFCLK` and `(node (ref "U_MCU") (pin "43"))` are absent from the committed
netlist *and* from a freshly generated one.

RED measured on pristine `7ead1e2e` with only the new test file copied in: both
parameters fail. GREEN now: 2 passed.

## C — `LoRa2021:LoRa2021_Castellated` resolved nowhere

Was: `fp-lib-table` declared one nickname (`base_station_lib` → `library.pretty`).
No `LoRa2021.pretty` exists in the repo or in KiCad's stock library root, so
`netlist_pad_map.py` reported 2 defects:

```
FAIL: U_LR1: LoRa2021:LoRa2021_Castellated DOES NOT RESOLVE: /usr/share/kicad/footprints/LoRa2021.pretty/LoRa2021_Castellated.kicad_mod
FAIL: U_LR2: ... (identical)
```

Fix: a `LoRa2021` nickname declared in the project's own `fp-lib-table`, pointing at the
**same declared path** as the existing nickname (`${KIPRJMOD}/library.pretty`) rather than
a second library directory, and
`library.pretty/LoRa2021_Castellated.kicad_mod` vendored into it.
The vendored file is byte-identical to `tracker/hardware/hub_board_diy/custom.pretty/`
`LoRa2021_Castellated.kicad_mod` (sha256 `465e7b98…`, md5 `e240c80b…`), which ADR-045 and
`docs/PCB-HANDOVER-FOR-JLCPCB.md` name as the DRC-clean 18-pad land set, and which pcbnew 9.0.9
confirms matches the two placed modules on
`docs/analysis/base-station-adr149/base_station_dual_lr2021_62x50.kicad_pcb` pad-for-pad
(that board is read only here and was not modified).

**Why a vendored copy and not `../hub_board_diy/custom.pretty`:** a sibling path was tried
first and resolves in the working tree, but the staged-index hook
(`scripts/git-hooks/pre-commit-netlist-pads.py`) copies only `tracker/hardware/base_station/`
into a scratch index and re-runs the gate there. Measured: working-tree gate PASS,
staged-index hook `FAIL: … DOES NOT RESOLVE: …/tracker/hardware/base_station/../hub_board_diy/…`
and rc=1 — the commit would have been blocked. Copying the file inside the project
directory keeps both paths honest. The six existing copies in the tree already disagree at
byte level (only `hub_board_diy`, `hub_board_f33_jlcpcb` and `output/pcb-handoff` share one
hash), so the duplicate is recorded as a copy of a named reference, not a new land set.

Regression: `test_lora_nickname_declared_and_resolves_to_checked_in_footprint` — nickname
declared once, resolves, holds pads 1–18, and sha256 equals the hub reference (so a silent
geometry edit fails). RED on pristine `7ead1e2e`.

## Wiring: the gate had to reach the hook that actually runs

`core.hooksPath` is `.githooks`, and `.githooks/pre-commit` never called
`scripts/git-hooks/pre-commit-board-gates.py`. A gate added only to that script would have
been unreachable on a real commit — the same "a guard nobody runs is not a guard" defect this
repository has already recorded twice. `.githooks/pre-commit` now invokes
`scripts/git-hooks/pre-commit-netlist-pads.py` directly and propagates its exit status
(`exit 2` with a printed REFUSAL if the gate file is absent), so it is not skippable by
deleting a script either.

Two controls bind that, added after the wiring was found missing:

- `test_active_hook_entry_point_invokes_the_pad_gate` — the text-level check, which failed
  RED before the wiring and would fail again if someone moved the gate back to an unreachable
  script.
- `test_real_commit_through_active_hook_refuses_phantom_pad` — two REAL `git commit`s through
  the shipped hook chain for a one-node net on pad 43 and for the clean netlist. RED before the
  wiring: the phantom commit succeeded. GREEN: it is refused with `pad '43'` named, `HEAD`
  does not move, and the clean commit is still created (so the hook is not merely refusing
  everything).

## Result

```
netlist-pad-map: PASS: 25 components, 106 connected nodes, 0 defects
```

Net count 33 → 32 (the phantom single-node net), 0 orphan nodes.

## Test baseline, honest comparison

Full root suite, same command in both trees, `-p no:cacheprovider`,
`--continue-on-collection-errors`:

- pristine `7ead1e2e`: **1262 passed, 33 skipped, 31 subtests** — 659.66 s
- this worktree, before the hook wiring (18 pad controls): **1289 passed, 33 skipped, 31
  subtests** — 707.15 s
- this worktree, final (20 pad controls + the fixture repair below): see `## Final`.

Delta is exactly the new controls. Same skip count, zero failures, zero collection errors on
both sides.

Targeted: `test_netlist_pad_map.py` + `test_base_station_v2_lr2021.py` 29 passed;
base-station neighbourhood (`test_netlist_v2_contract`, `test_base_station_power_budget`,
`test_base_station_v2_drev`, `test_regulator_pinmap_v2`) 55 passed.

`scripts/param_ssot_check.py` → `VERDICT: PASS (exit 0)`.

## Fixture repair forced by the new wiring

Wiring the pad gate into `.githooks/pre-commit` broke three controls in
`tests/test_regulator_active_commit.py`, and the failure was real, not cosmetic: that file
drives **real `git commit`s** in a temp repo built from a short allow-list of copied files.
Once the active hook ran the pad gate, the temp repo had the gate *script* but not its *data*
(`fp-lib-table` and `library.pretty`), so the gate fell back to the stock KiCad root,
found no `LoRa2021.pretty`, and refused every candidate commit — including the clean ones
the positive control requires. Measured before the repair: `3 failed, 13 passed`.

Repair: the fixture now also carries `tracker/hardware/base_station/fp-lib-table` and
`library.pretty/`, so the gate resolves exactly as it does in the real tree. Measured after:
`16 passed`.

This is the second time in this change that a gate's *inputs* had to travel with the gate
(the first was `../hub_board_diy` vs the staged-index sandbox). It is the same defect shape:
a gate that cannot reach its inputs reports a defect it did not measure.

## Final

Full root suite, same command, `-p no:cacheprovider --continue-on-collection-errors`,
after the fixture repair: **1291 passed, 33 skipped, 31 subtests, rc=0** — 539.57 s
(log `/tmp/FINAL-full.log`). Pristine `7ead1e2e` baseline for comparison: 1262 passed,
33 skipped. Delta +29 = 20 `test_netlist_pad_map.py` + 9 `test_base_station_v2_lr2021.py`,
with `test_regulator_active_commit.py` back at its original 16 controls.

NOT proven by any of this: electrical function, ERC, DRC, order readiness. Pad existence and
library resolution only.

## Reproduce

```
/usr/bin/python3 tracker/hardware/base_station/gen_base_station_netlist_v2.py   # zero diff vs committed
/usr/bin/python3 tracker/hardware/netlist_pad_map.py \
    --netlist tracker/hardware/base_station/base_station_v2.net --require-refs U_MCU,U_LR1,U_LR2
/usr/bin/python3 scripts/git-hooks/pre-commit-netlist-pads.py                    # rc=0
/usr/bin/python3 -m pytest tests/test_netlist_pad_map.py tests/test_base_station_v2_lr2021.py -q
```
