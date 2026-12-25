# Field-serviceability bounded milestone report

Status: documentation draft delivered; hardware conversion and qualification pending.
Date: 2026-12-25. Method: inspect current base-station v2 generator/netlist and
ADR index, document interface requirements, read-only delegated draft review,
then repository regression and documentation checks. No board was operated.

## Provenance

Fresh `git fetch origin --quiet` succeeded. Observed before edits:

```text
branch: pr/field-serviceability
HEAD:          fce0d7d421ac50a13b046c642a805562505a89c5
origin/master: fce0d7d421ac50a13b046c642a805562505a89c5
ahead/behind: 0 0
```

Current roadmap: `docs/roadmap-ground-station.md`, not the historical flight
`tracker/hardware/ROADMAP-v5-pcb.md`. Hardware source remains
`tracker/hardware/base_station/gen_base_station_netlist_v2.py` and
`tracker/hardware/base_station/base_station_v2.net`; neither was edited.

## Delivered and reviewed

- Ground-station roadmap now carries FS0–FS7, with actual mating parts/drawings,
  mated height, contact current/derating, retention and keying as blocking fields.
- Interface draft and unnumbered ADR draft under `docs/base-station/` cover two
  radios AND S3, cold-swap only, retained/keyed daughterboards, programming access,
  strain relief, grounding, USB/SPI integrity, power and identity/config recovery.
- Read-only delegated draft review found one material wording issue: checking
  discharge with all supplies absent does not test back-power. Corrected FS6
  and interface requirements to test each source and permitted combinations.
  This is a separate-reader documentation review, NOT a cross-family engineering
  sign-off. Cross-family and mechanical acceptance reviews remain pending.
- Source inspection found J_SWD comment/emitted-net disagreement and MCU_TX/RX
  absent from the U_MCU mapping. Service wiring must be reconciled in FS2.

## Decisions and limits

Propose soldered modules on replaceable assemblies; reject unretained contacts
and hotplug. These choices satisfy the requested ground-service boundary without
changing the flight hardware. Connector selection is OPEN: there is no verified
mating pair, dimensional stack or rating evidence. Placement/routing is prohibited
until those fields close. No cost, height or mass is invented. RF revalidation
remains mandatory despite module-native antenna attachment. Physical pad primitive
counts are not unique module-pin counts; F33 J_VCC is flight-only context.

No schematic-change exemption is claimed. No fabrication, procurement, routing,
mechanical modification or bench swap occurred; existing flight files are untouched.

## Verification and reproduction

Run from the worktree root:

```sh
python3 scripts/param_ssot_check.py
python3 -m pytest tests/test_base_station_v2_lr2021.py tests/test_base_station_v2_drev.py -q
python3 -m pytest tests/test_adr_numbering.py -q
git diff --check
git diff --name-only fce0d7d421ac50a13b046c642a805562505a89c5
```

Observed parameter registry PASS; base-station regression suite: **16 passed**.
These checks validate existing source invariants, not physical serviceability.
ADR-numbering and relative Markdown-link checks are recorded in the delivery summary.
No dedicated generic Markdown test suite was found in the inspected CI workflows.

## Remaining work

FS1 actual mating-part evidence; FS2 schematic/carrier and electrical validation;
FS3 placement review; FS4 routing/DRC; FS5 physical mechanical verification;
FS6 power/USB/SPI and baseline-versus-swapped RF tests; FS7 repeated field-swap
acceptance, including S3 identity/config restore. Set numeric acceptance limits
before executing bench tests. Promote the ADR only after the required reviews.
The parent owns merge and tracked-task closure; a feature-branch push is not DONE hardware.

## Publication note

`REPORT.md` is ignored by repository policy and remains worktree-local. This
tracked `MILESTONE.md` preserves its report content. GitHub feature-branch push
succeeded; ngit push was blocked by missing signer authentication. ADR-numbering
tests: **3 passed**; push hook: **59/59** regression checks and **16/16** simulation
criteria passed. These remain software checks, not hardware evidence.
