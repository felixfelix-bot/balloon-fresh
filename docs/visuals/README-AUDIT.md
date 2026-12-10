# README audit checkpoint — 2026-12-10

Scope: entire 594-line baseline README read at `a99d6ea1`; open PR list
searched (up to 500 entries) for README/visual/QO/tracker overlaps: none found.
This bounded image checkpoint is **not a completed per-product hardware audit**.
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
| Flight hub | ADR-155 identifies v11 S3, while received boards are v10. Compare `tracker/hardware/hub_board_v11_stage1.kicad_pcb`, `docs/analysis/bulk-route-20261107/v11-dbp2-spec.kicad_pcb`, v11 schematic, SSOT pinmap and manufactured v10 archive. Establish one canonical current artifact; these are candidates, not an asserted winner. |
| Wing | `docs/boards/GALLERY.md` depicts `tracker/hardware/wing_board/wing_board_v9.kicad_pcb`. Reconcile later wing revisions, ADR-049 and actual manufactured batch; do not promote the old render. |
| Base station | Gallery points to v1 placement; ADR-155 retires RP2040 routed boards. Reconcile current S3 schematic/netlist/PCB parity and regulator-v2 repairs with the live delivery roadmap. No current source-hashed PCB render is certified by this checkpoint. |
| Power/regulator | Read current v2 source, netlist and independent board mapping against ADR-161 and `REGULATOR-V2-PINMAP-VERIFICATION.md`; inspect PR #807 power-budget independently. Do not copy roadmap PR-state prose as live truth. |
| Pre-stretch | Roadmap explicitly requires `tracker/hardware/pressure-controller-core/routing/batch6.kicad_pcb`, not only earlier placement. Reconcile with accepted MCU and actuator-readiness gates. |
| Moving tracker | Pin selected mechanics/controller revisions and licences, both-axis output feedback and interface decision. Scene is deliberately generic and is not a SatNOGS mechanical model. |
| Current gallery | Once canonical artifacts are established, export matching board views with full source SHA256, command/tool versions and readiness captions. No source-qualified *current* gallery was generated here. Keep old gallery as archive. |
| Historical tests/bench instructions | Check `feat/2g4-sweep` availability, release ZIP existence, make targets, serial timing claims and run-command working directories. README's test snippet nests `cd firmware/e80-stm32-bench/tools` after already entering the bench directory; repair in a separately exercised bench-doc pass. No flashing or RF run was attempted. |
| Broader claims | Audit historical cost curve provenance, feature/throughput and FIPS reference claims against their exact artifact revisions; not revalidated by visual work. |

## Visual review boundary

Topology: one correction cycle; final vision verdict **CLEAN**. Scene: two
correction cycles, then stopped at limit. Residue: silver SDR blends with the
open enclosure and is partly obscured by badge 02. Parent review confirmed
all equipment groups, no clipping or misleading drawn connections; individual
SDR visibility remains incomplete. Neither vision tool response exposed a
served model ID, so none is claimed. Text bounds and pairwise text collisions
are mechanically guarded in the renderers, not inferred from vision.

Phone view: topology is portrait with vector enlargement available. Scene is
landscape and its detailed key requires tap/zoom on narrow screens. No claim
that every scene label is readable at 360 CSS pixels; do not shrink fonts to
hide this limitation. Full-resolution files remain linked from README.
