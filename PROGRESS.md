RFA-1c detour automation: default-ON + --no-detour escape hatch

finding: boards still run pre-fix fw 5fa7912; no write path to MCU
status: runner patch + 5 regression tests (21/21 green)
files: firmware/e80-stm32-bench/tools/rfa1b_pram_matrix.py, test_rfa1b_pram_matrix.py

bridge-core host consumer: WIP savepoint (salvage lane, 2026-12-04)

finding: prior worker's nested fork edits (4 modified + 3 untracked incl vendored crates/bridge-core and adapter test) were invisible to parent git under the build/ gitignore; 40 calls spent with nothing tracked
status: WIP — 0002-bridge-core-consumer.patch generated from nested checkout (7 files, +335/-46), applies clean to fresh clone @ pin 8155e5ff; e2e + unit + C++ host gates re-run this session; bootstrap NOT wired, fresh-clone repro still open; report: reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md
files: reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch, reference/fips-lr2021/scripts/{gen-patch0002-from-checkout.sh,check-bridge-core-parity.sh}, reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md

bridge-core host consumer: bootstrap wired + parity fixed (2026-12-04, session 2)

finding: bootstrap-fips.sh never applied patch 0002 (clone+checkout only); check-bridge-core-parity.sh died on undefined $root (set -u) and its Cargo.toml normalization stripped vendored [lib] but not canonical [workspace] — parity unachievable by construction
status: CLOSED gates 1/2/4 of prior report §4 — bootstrap now applies patch on fresh clone, is idempotent via reverse-apply detection (sees untracked patch-created files, never resets/cleans), refuses wrong pin before apply, preserves dirty conflicting trees byte-exact with cause printed; parity fixed and passing on the real tree; gen-patch0002 regen == tracked (sha256 fed0ded1…, deterministic)
tests: tests/test_bootstrap_fips.py NEW — 6 tests, TDD RED proven against original scripts (6/6 fail) then GREEN 6/6 in 2.73s; real-tree bootstrap idempotence + parity verified live
files: reference/fips-lr2021/scripts/{bootstrap-fips.sh,check-bridge-core-parity.sh} (modified), tests/test_bootstrap_fips.py (NEW), docs/BRIDGE-CORE-CONSUMER-2026-12-04.md §7, PROGRESS.md
remaining: fresh-clone mock e2e + coverage 80% (next milestone), cross-family review at merge time; report: reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md

v11 cut on-time: datasheet-backed NON-retriggerable one-shot (2026-12-16)

finding: installed SN74LVC1G123 is retriggerable to 100% duty (SCES586E p12) so no R/C bounds a wedged channel; surveyed six datasheets and LTC6993-1 (Rev F) is the ONLY part that is device-level non-retriggerable AND publishes an over-temperature width limit at ~220 ms. Table 2 p14 RETRIGGER=No, p14 "no affect until the completion of the one shot", p10 "will ignore additional trigger inputs". NDIV=32768/DIVCODE 5 + RSET=336k -> 220.201 ms nominal, 212.53-227.94 ms worst case, 2.770/2.867 J vs 16.35 J usable bank.
trap: only 1 of 8 DIVCODE settings reaches 220 ms; DIVCODE 6 (the "long pulse" code) has a 262.1 ms MINIMUM and at RSET=336k yields 1761.6 ms = 22.2 J, more than the whole bank. The DIV divider (1000k/523k vs 1000k/681k, 158k apart, both valid 1% E96) is safety-critical and ungated.
NOT a safety closure: ISET<500nA runs indefinitely (p10), mitigated to a finite 440.4 ms by two parallel 672k legs but both-open still unbounded and needs the ADR-051 s2.5.1 arming gate v11 lacks; DIVCODE moving mid-pulse (p15); re-fire bounded per edge but NOT in aggregate. safety_closure OPEN, actuation not authorised.
rejected with reasons: SN74LV221A (non-retriggerable p10 but 220 ms is ~220x outside its characterised C with no max Rext, p5/p7), MC14528B (device is retriggerable p1; Fig 8 p7 is a circuit), TLC555 (p14 held-low extends, RESET+TRIG reinitiates; only 0-70C C grade takes 3.3 V, p4), SN74LVC1G123 (100% duty), SN74LVC1G74 latch (no time base).
not obtained: 74HC221/SN74HC221A, CD74HC221A -- all PDF endpoints returned HTML; UNVERIFIED, next part to fetch if cost rejects LTC6993-1.
gates: param_ssot_check PASS (exit 0); test_v11_monostable_candidates.py 25/25 (exit 0); pytest 25 passed; HBC_DATASHEET_DIR=/nonexistent -> 24/25 with quote gate FAILING (exit 1), proving the verifier is not a no-op. Eight negative controls, three real defects in this gate found and fixed via them.
files: docs/analysis/V11-MONOSTABLE-NONRETRIGGERABLE.md, docs/analysis/v11_monostable_candidates.json, docs/analysis/test_v11_monostable_candidates.py
branch: pr/v11-mono-nonretrig @ e126aab4, pushed to origin. No board/BOM/schematic/registry edit, no purchase, no measurement claimed.
