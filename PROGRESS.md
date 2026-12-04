RFA-1c detour automation: default-ON + --no-detour escape hatch

finding: boards still run pre-fix fw 5fa7912; no write path to MCU
status: runner patch + 5 regression tests (21/21 green)
files: firmware/e80-stm32-bench/tools/rfa1b_pram_matrix.py, test_rfa1b_pram_matrix.py

bridge-core host consumer: WIP savepoint (salvage lane, 2026-12-04)

finding: prior worker's nested fork edits (4 modified + 3 untracked incl vendored crates/bridge-core and adapter test) were invisible to parent git under the build/ gitignore; 40 calls spent with nothing tracked
status: WIP — 0002-bridge-core-consumer.patch generated from nested checkout (7 files, +335/-46), applies clean to fresh clone @ pin 8155e5ff; e2e + unit + C++ host gates re-run this session; bootstrap NOT wired, fresh-clone repro still open; report: reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md
files: reference/fips-lr2021/fips/patches/0002-bridge-core-consumer.patch, reference/fips-lr2021/scripts/{gen-patch0002-from-checkout.sh,check-bridge-core-parity.sh}, reference/fips-lr2021/docs/BRIDGE-CORE-CONSUMER-2026-12-04.md
