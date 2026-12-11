# README fact audit — 10 December 2026

Scope: README text only. No circuit, PCB, firmware or approved-architecture
changes. Base tree `079be6f9` (after PR #808 merged its rendered figures; that PR
supplies the receive-first topology and concept scene, so this audit does not
duplicate them).

Each row is a claim that was wrong or unsupported, the evidence, and the
command that reproduces it.

| # | README claim (before) | Correction | Evidence / reproduce |
|---|---|---|---|
| 1 | `git checkout feat/2g4-sweep` in Getting Started and both Quick Start blocks | Removed — the branch does not exist on the remote; master carries the bench firmware | `git ls-remote --heads origin` (no `feat/2g4-sweep`; `main` and `range-tests` do exist) |
| 2 | `sudo apt install ... arm-none-eabi-gcc ...` | `gcc-arm-none-eabi` (the installable package); bare `pip install` replaced with a venv (PEP 668) | `dpkg -S /usr/bin/arm-none-eabi-gcc` → `gcc-arm-none-eabi: 15:13.2.rel1-2` |
| 3 | `gap` documented as milliseconds | microseconds | `firmware/e80-stm32-bench/tools/e80_bench_ctl.py` uses `gap_us`; `configs/outdoor-10.json` values (5000/10000) are µs |
| 4 | ZIP "contains" list included `configs/envelope-4cfg-max.json` | Only `configs/outdoor-10.json` is staged; list corrected | `bash firmware/e80-stm32-bench/tools/create-range-test-zip.sh` then `unzip -l firmware/e80-stm32-bench/e80-range-test-*.zip` |
| 5 | `hardware/` described as "PCB design files (KiCad), enclosure CAD" | `hardware/` holds enclosure/dish CAD only and **no** `.kicad_pcb`; boards live in `tracker/hardware/` | `find hardware -name '*.kicad_pcb'` → empty; `ls tracker/hardware/*.kicad_pcb` → 15 boards |
| 6 | "one high-power F33 transmitter plus one low-power receiver … SX1280 ranging" with no identity caveat | Added the E28 chip-identity conflict and the single-exclusive-2.4 GHz-slot rule | `docs/OPEN-ITEMS-E28-CHIP-IDENTITY.md` (`Status: UNRESOLVED`); `docs/fab/V9-RADIO-SLOT-CONSOLIDATION.md` R7; `docs/adr/119-v10-radio-sites.md` |
| 7 | No statement of which board/netlist evidence exists | Added the unrouted v2 netlist row (25 components: ESP32-S3-WROOM-1U, two LR2021 sites, 9–18 V input) | `grep -c '(comp (ref' tracker/hardware/base_station/base_station_v2.net` → 25 |
| 8 | No imagery provenance statement — old v9 renders sat next to "current" text | Added a photographs/imagery section: one genuine arrival photo, **no** whole-setup photo, v11 measured-footprint figure labelled placement-only with its recorded DRC counts | `docs/boards/arrival-v10.jpg`; `docs/analysis/figures/hub-v11-measured-layout.png`; `docs/analysis/hub-layout-figure.md`; `docs/analysis/V11-VERDICT.md` §3 |

## Board numbers used in the README (measured, not guessed)

```
/usr/bin/python3 - <<'PY'
import pcbnew
b = pcbnew.LoadBoard('tracker/hardware/hub_board_v11_stage1.kicad_pcb')
print(len(b.GetFootprints()), len(b.GetTracks()))       # 49 782
PY
```

- v11 stage-1: 49 footprints, 782 track/via objects, 72.1 × 80.1 mm, 53 %
  courtyard union (figure subtitle, generated from the same file).
- Legacy `base_station_v1_placed_v2.kicad_pcb`: 44 footprints, 0 tracks — an
  unrouted RP2040-era placement (it still contains `RP2040-QFN-56`), i.e. it is
  **not** the S3 v2 design.
- DRC counts are quoted from `V11-VERDICT.md`, recorded earlier; they were not
  re-run for this documentation change.

## Checks run

- `python3 docs/visuals/check_visuals.py` → PASS (55 README destinations/anchors, 3 hashes, topology invariants)
- `python3 scripts/param_ssot_check.py` → PASS
- `python3 -m pytest tests/test_param_ssot.py tests/test_claim_provenance.py -q` → 24 passed, 1 skipped
- `git diff --check` → clean
- `make -C firmware/e80-stm32-bench firmware` → success; `make -C firmware/e80-stm32-bench range-dry-run` → exit 0 (reads the 868 MHz preset)

## Deliberately not changed

- Historical v9 ERC/DRC findings, cost curves and the arrival photo stay, with
  their existing "historical" framing; rewriting them would erase provenance.
- The harmonized `--dry-run` refusal of four 2.4 GHz rows under spec §9 is a real
  blocker; it is not papered over here.
- No real-world whole-setup photograph was found, and none was synthesised.
