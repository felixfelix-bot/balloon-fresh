# Control endpoint validation visual

Deliver `control-endpoints.png` as the single progress artifact. It combines an actual KiCad SVG crop of U_C with a key derived from parsing the checked-in netlists. Hardware unchanged; not a PCB routing view. Source schematic annotation overlaps are retained and explicitly acknowledged, not repaired or concealed.

Reproduce from repository root:

```sh
python3 docs/analysis/control-endpoint-visual/generate.py
```

Requirements: Python 3 standard library, kicad-cli, rsvg-convert. `data.json` preserves full source paths, SHA256 hashes, HEAD and every node on the eight compared nets. Generator asserts one U_C node on each flight control and two nodes (U_LR1, U_MCU) on each reference control. Reference pins are not flight assignment proposals. Full native export is retained under source-export; the composite SVG embeds a cropped view, with no schematic edits.

## Verification

- Fresh fetch succeeded. HEAD and origin/master both d4475a5fb6ce570998b5f114812538fbdbf48b04; ahead/behind 0/0. Fetch emitted existing loose-object/gc warnings.
- `python3 scripts/param_ssot_check.py`: PASS, exit 0.
- Generator: exit 0; four single-node flight controls verified against four two-node LR1 reference controls.
- Initial vision inspection identified existing schematic annotation collisions and excessive empty crop space. Tightened crop and added an explicit source-overlap note; did not alter source.
- Final Astra consult: APPROVED; served model gpt-6-astra. `visual-review.txt` preserves its answer. Approval is for readability and honest scope only, not independent electrical validation.
- Final git diff showed no changed .net, .kicad_sch or .kicad_pcb. Existing code/test modifications were left untouched. No commit made.

Consult command:

```sh
python3 /home/c08r4d0r/repos/hermes-orchestration/scripts/fleet/visual_consult.py docs/analysis/control-endpoint-visual/control-endpoints.png --ask 'Inspect this validation-status artifact. Source schematic overlaps are explicitly acknowledged and must not be changed. Is the endpoint key readable without clipping, and does it honestly distinguish hardware unchanged/netlist connectivity from routing? Return VERDICT: APPROVED, PARTIAL, or CHANGES_REQUESTED. Do not infer net facts beyond visible text.' --out docs/analysis/control-endpoint-visual/visual-review.txt --emit-evidence --timeout 100
```
