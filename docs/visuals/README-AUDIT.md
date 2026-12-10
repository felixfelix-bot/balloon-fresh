# README audit checkpoint — 2026-12-10

Scope: entire 594-line baseline README read at `a99d6ea1`; open PR list
searched (up to 500 entries) for README/visual/QO/tracker overlaps: none found.
This bounded image checkpoint is **not a completed per-product hardware audit**.
Update 2026-12-10 (second pass): one targeted scene fix plus a read-only
canonical-artifact evidence pass at `91971d9f`. The table below now records
which products the evidence resolves and which stay explicitly unresolved.
No PCB, firmware, physical hardware or other worktree was changed.

## Corrected in this checkpoint

- Replaced unreadable top ASCII topology with source-rendered SVG/PNG and added
  explicitly conceptual 3D perspective; no photograph or mechanical qualification
  is implied. Local RX accepted direction is distinguished from untested wiring.
- New fleet architecture is ESP32-S3-WROOM-1U, not C3. Owning records:
  [ADR-155](../adr/155-esp32-s3-is-the-fleet-mcu.md),
  [ADR-089](../adr/089-application-mcu-esp32-s3.md) and
  [`application_mcu` entry in the SSOT registry](../ssot/parameters.json)
  (entry named “Application MCU on the flight board”). ADR-037/069 corroborate
  the earlier S3 selection. C3/RP2040 bench identities were preserved, not renamed.
- Separated chosen architecture, PCB implementation claims, received v10 batch
  and verified readiness. The v10 photograph is linked as a dated arrival record,
  not embedded next to claims of current S3/v11 implementation.
- Removed stale v9 gallery table from current overview. Its README hub 57/59
  count even disagreed with gallery 59/59. Neither is refreshed evidence.
- Archived the old system image instead of retaining live claims of SX1280,
  four wings, cellular backhaul and no ground path without revision context.
- Marked old fabrication “honest state” findings and C3 BOM historical.
- Marked the German `range-tests`/`main` appendix historical: it incorrectly
  described master as a branch missing the harmonized console/spec.
- Replaced two ambiguous `../../releases` links with explicit repository URLs.
  Local Markdown destination/heading checks found no remaining missing README
  paths or unresolved heading anchors after adding these audit documents.
  External service availability was **not** link-checked.

## Exact remaining follow-up (do not describe as completed)

| Product / subject | Evidence to reconcile next |
|---|---|
| Flight hub — **evidence checked, still unresolved** | ADR-155 establishes S3-WROOM-1U. Both v11 candidates carry that footprint but are not interchangeable: `tracker/hardware/hub_board_v11_stage1.kicad_pcb` (`09ae5819…578309`, 49 footprints / 730 segments) and `docs/analysis/bulk-route-20261107/v11-dbp2-spec.kicad_pcb` (`84be500e…4d4dde`, 49 footprints / 2931 segments). Schematic `tracker/hardware/schematics/flight_board/v11_flight.kicad_sch` and `tracker/hardware/connectivity/v11_pinmap.reg` both name 1U, but no schematic/pinmap/board parity is proven. **No canonical winner; README now says so instead of implying v11 is done.** |
| Wing — **unresolved, unchanged** | `docs/boards/GALLERY.md` depicts `tracker/hardware/wing_board/wing_board_v9.kicad_pcb` (`34f10377…fcd2fa`, 15 footprints / 20 segments). No later `wing_board_v*` exists; `wing_interconnect_v1.kicad_pcb` is a different board, not a successor. ADR-049 is **Proposed, not human-accepted**. Keep the v9 render archived, not canonical. |
| Base station — **resolved as unresolved** | `base_station_v2.net` (`0710bd6d…58278b`) contains S3-WROOM-1U, but `base_station_v1_placed.kicad_pcb` and `base_station_v1_placed_v2.kicad_pcb` (`095d0278…6afe61af`) and `base_station_v1.kicad_sch` all still contain RP2040, zero routing. The “v2” placement filename is not an S3 implementation. No S3 PCB or parity exists, and none is claimed. |
| Power/regulator — **source only, board open** | ADR-158 settles TPS62163DSGR fixed 5 V; ADR-161 governs corrected pin maps. Generator/verification report show pads repaired **in source**; `REGULATOR-V2-PINMAP-VERIFICATION.md` leaves board parity and qualification pending, and ADR-158 says R_FB1/R_FB2 are not fitted while the v2 source still carries a 0 Ω R_FB1 to GND. PR #807 state not re-checked here. |
| Pre-stretch — **candidate only** | `pressure-controller-core/routing/batch6.kicad_pcb` (`1749eda0…ce15c6`, 26 footprints / 136 segments) is the roadmap-named candidate, but it carries ESP32-S3-WROOM-1 (**not 1U**) and TPS62160DSGR; actuator protection, firmware and physical gates stay open. |
| Moving tracker — **open, scene stays conceptual** | ADR-160 fixes both-axis output-shaft feedback; the AS5601 family is a candidate, not a part decision. Mechanic revisions, licences, interface and subordinate-MCU exception remain open per the delivery roadmap. |
| Current gallery — **remains deferred** | No canonical artifact won, so no new source-qualified gallery was generated. README and the gallery page label the v9 gallery historical; hashes above are of candidate files, not an endorsement. |
| Historical tests/bench instructions — **partly resolved** | The nested `cd` was removed: section 9 now runs every command from the repository root with `make -C` / explicit `tools/` paths, and the suite path was corrected to `firmware/e80-stm32-bench/tools/` (the `tests/` tree is C only). Verified without hardware: `make -n` for `firmware`, `test-host`, `range-dry-run` all resolve; `pytest tools/` collected 1243 pass / 8 skip with **two pre-existing failures** (`test_giftwrap_single_path.py::test_kind_constant_definitions_are_pinned`, `cvm_relay_test.py` fixture error) that are documented in the README rather than hidden. `feat/2g4-sweep` branch existence, release ZIP contents and serial-timing claims: **not re-verified**. No flashing or RF run. |
| Broader claims | Audit historical cost curve provenance, feature/throughput and FIPS reference claims against their exact artifact revisions; not revalidated by visual work. |

## Visual review boundary

Topology: one correction cycle; final vision verdict **CLEAN** (unchanged).

Scene: the residual SDR obscuration was fixed by one targeted pass, not an
aesthetic rewrite — the SDR module is now drawn exploded above its seat with a
stem to the mounting position and its own badge `02a`, so the enclosure and
badge 02 no longer hide it. The scene key and README caption say "exploded
(02a)". The balloons' antenna legend no longer says "nondirectional": it reads
"Small wire antennas (schematic)", matching the plain wire segments actually
drawn. Vision verdict after this pass: SDR clearly visible, no clipping, no
text collisions, no misleading connections. Renderer text-bounds/collision
guards still assert mechanically (29 text boxes, zero collisions). Neither vision tool response exposed a
served model ID, so none is claimed. Text bounds and pairwise text collisions
are mechanically guarded in the renderers, not inferred from vision.

Phone view: topology is portrait with vector enlargement available. Scene is
landscape and its detailed key requires tap/zoom on narrow screens. No claim
that every scene label is readable at 360 CSS pixels; do not shrink fonts to
hide this limitation. Full-resolution files remain linked from README.
