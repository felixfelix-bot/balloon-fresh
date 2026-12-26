# Field-serviceability bounded milestone report

Status: documentation draft + FS1 connector evidence delivered (FS1 **PARTIAL**);
hardware conversion and qualification pending. Nothing has been mated or measured.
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

## FS1 connector-evidence increment (2026-12-25, same day)

Deliverable: [CONNECTOR-SELECTION.md](CONNECTOR-SELECTION.md). Method: direct fetch of
manufacturer product pages, component specifications, technical drawings and series
catalogs; every figure carries its URL and a CONFIRMED / NOT PUBLISHED / NOT TESTED
label. Nothing was mated, measured or purchased.

Outcome: **FS1 moved from OPEN to PARTIAL, not closed.**

- Selected candidate: Harwin Datamate J-Tek 2.00 mm jackscrew pair. Carrier male
  `M80-5101642` (internal-thread jackscrews + 3.5 mm board-mount studs) mating
  daughterboard female `M80-4001642` (captive hex slotted jackscrews); radio 2 uses
  `M80-5102042`/`M80-4002042` (10+10) and S3 `M80-5103442`/`M80-4003442` (17+17).
- Ratings read from `C005` issue 31 and the `DRG-00796`/`DRG-01235` customer
  information sheets: 3.3 A single-contact / 3.0 A all-contacts-loaded per contact at
  25 °C, derating to 2.6 A / 2.2 A at 85 °C; 20 mΩ initial (25 mΩ conditioned);
  500 mating cycles; 2.8 N max insertion, 0.2 N min withdrawal per contact; −55…+125 °C.
- Mated height **7.30 mm** for male vertical THT ↔ female vertical THT, from the
  Datamate J-Tek Mating Profiles table. Tolerance is NOT published on that page.
- Retention is the jackscrew, not a plastic latch: `C005` §2.1.4 states the published
  vibration (10 G / 20 G) and shock severities hold only "with mating jackscrews or
  latches fully utilized". That is the evidence that retention is independent of
  contact friction.
- S3 needs its own connector: ~25 logical nets plus ground returns do not fit 16
  contacts; 17+17 also makes S3 mechanically non-insertable into a radio slot.
- 2.54 mm families were evaluated first and rejected on documented numbers: Samtec
  `SSW`/`SSQ`+`TSW` = **friction-only retention** (the product spec sheet itself
  recommends adding standoffs or jackscrew standoffs), with a **cycle-count conflict
  between two Samtec documents — catalogue says 100 max, the product spec sheet says
  1000 cycles pass** — so cycles are NOT the disqualifier and the governing datasheet
  is unresolved; Harwin `M20` = adequate
  life but the latched board-to-board pair, mated height and keying proof were not
  locatable (kept as named fallback); Samtec `IPL1` = keyed and latched but
  wire-to-board, cannot join two PCBs. Hirose DF40 rejected at 0.3 A / 30 cycles.

Still open and blocking placement: mated-height tolerance and 3-D stack; radio A vs
radio B differentiation (this family has no coding keys, so differing position count
is the only proof); pull-out/cable-pull load; USB differential integrity through the
pair; local temperature rise; price/MOQ/lead time.

## FS2/FS4 USB interconnect decision increment (2026-12-26)

Deliverable: [USB-INTERCONNECT-DECISION.md](USB-INTERCONNECT-DECISION.md). Evidence-only,
fail-closed record for how the S3's native `USB_DP`/`USB_DN` crosses the removable-carrier
boundary. Nothing placed, routed, mated or ordered; no SI value invented.

Outcome: **FS2/FS4 USB remains OPEN** (three options compared, none selected).

- The load is **Full-Speed USB 2.0 OTG (12 Mbps), no High-Speed** — CONFIRMED from the
  Espressif ESP32-S3 datasheet text held in-repo; ADR-166 already sized the uplink at
  ~1.4 Mbps. `USB_DP`/`USB_DN` are currently single-node dangling nets on `U_MCU` 13/14.
- Harwin **HT019** (report HT01902 Issue 2, 01/12/2022) fetched and read: tested parts
  are the **L-Tek latched** `M80-8671005`/`M80-8871005`, not the selected J-Tek pair;
  impedance chart 104.5–110 Ω vs USB 90 Ω; **−3 dB between 1750 and 1800 MHz**; impedance
  band 50 MHz–1 GHz, insertion loss 50 MHz–2 GHz.
- **Two limits make HT019 inconclusive either way:** (1) wrong part (L-Tek, not the
  selected J-Tek); (2) off-band — characterised only from 50 MHz up, whereas the S3's
  Full-Speed link sits near 12 MHz. It is evidence about a band we do not use, on a part
  we did not select. The in-repo "marginally outside USB 2.0" quote was **not located**
  in HT019 as fetched (NOT RE-VERIFIED).
- Options: (A) FS-only across the J-Tek mezzanine — bench FS eye/enumeration unrun;
  (B) dedicated USB-C/service connector — recommended fail-closed default pending bench;
  (C) no S3 mezzanine — operator scope call, would remove USB from this milestone.
- Fail-closed matrix U1–U9 records what is CONFIRMED (S3 FS-only; no HS qualified; FS
  payload fits) vs NOT TESTED (FS operation through the pair, eye, return path).

## Remaining work

FS1 documentation is PARTIAL (candidate pair evidenced); close the remaining FS1 fields
(mated-height tolerance/3-D stack, radio-A/B differentiation, pull-out load, USB
integrity, availability) before FS3; FS2 schematic/carrier and electrical validation;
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
