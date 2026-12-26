# Field-serviceability FS1: mating-connector selection evidence

Status: FS1 PARTIAL
Date: 2026-12-25. Scope: select a documented mating connector pair for the
removable ground-station LR2021 carriers, decide whether the S3 controller needs
its own distinct connector, and record what a vendor page does and does not
prove. No board was built, mated, measured or purchased. Placement, routing and
fabrication remain blocked.

Every figure below is marked:

- **CONFIRMED** — read from the page/PDF cited in that row (URL given).
- **NOT PUBLISHED** — the cited document does not state it; treated as an open
  field, never filled with an estimate.
- **NOT TESTED** — an electrical/RF bench measurement nobody has performed.

## 1. Baseline and method

Branch `pr/field-serviceability`, base `fce0d7d4`. Requirements come from
[interface spec](../../base-station/FIELD-SERVICEABILITY-INTERFACE.md) §"Mandatory
constraints before connector freeze": exact mating pair and orderable suffixes,
both drawings, keying/polarization, retention independent of contact friction,
contact current with simultaneous-load derating, mating cycles, mated height.
Method: manufacturer and distributor documents fetched directly (Harwin product
pages, Harwin component specifications and technical drawings, Samtec catalog
pages, Hirose catalog), then compared against those requirements. 2.54 mm keyed
families were evaluated first, as instructed; they failed and the record of why
is kept in §4 so the next reader does not re-shortlist them.

## 2. Selected candidate pair — Harwin Datamate J-Tek (2.00 mm)

**Family basis, CONFIRMED** (`C005` component specification, M80 & M83 series,
issue 31 / 02.02.18, <https://content.harwin.com/m/af82fc432c606a31/original/C005-C005XX-Component-Specification-Datamate-M80-and-M83-Series-2-00mm-4-00mm-pitch-High-Reliability.pdf>):
"fully shrouded unsealed connectors with replaceable contacts"; "The connector is
polarised to prevent mis-matching and can be produced with a latching feature
(L-Tek) or in a jackscrew (J-Tek) format".

**Jackscrew is the retention feature we need, not the latch.** Appendix 4 of the
same spec is a defined `Test for Latch Integrity`, and §2.1.4 states vibration
and shock severity apply "In all cases, mating jackscrews or latches are fully
utilized" — i.e. the vendor's stated vibration/shock performance is predicated on
the retention hardware being engaged, which is exactly the independence-from-
friction property FS1 demands. L-Tek (plastic latch) is **not** selected.

### 2.1 Order codes

| Role | Half | Exact order code | Description as published | Source |
|---|---|---|---|---|
| Carrier side (fixed) | Male plug, vertical THT, internal-thread jackscrews + 3.5 mm board-mount studs | `M80-5101642` | "Double Row, 3mm PC Tail connector with 3.5mm board mount jackscrews - 16 contacts (8+8)", gold contact / tin tail | <https://www.harwin.com/products/M80-5101642> |
| Daughterboard side (removable) | Female receptacle, vertical THT, captive hex slotted jackscrews | `M80-4001642` | "Double Row, 3mm PC Tail connector with Hexagonal slotted jackscrews - 16 contacts (8+8)", gold contact / tin tail | <https://www.harwin.com/products/M80-4001642> |
| Radio slot B (differentiated) | Male / female, 10+10 | `M80-5102042` / `M80-4002042` | "10+10 Pos. … 20 contacts (10+10), same styles" | <https://www.harwin.com/products/M80-5102042>, <https://www.harwin.com/products/M80-4002042> |
| S3 controller | Male / female, 17+17 | `M80-5103442` / `M80-4003442` | "34 contacts (17+17), same styles" | <https://www.harwin.com/products/M80-5103442>, <https://www.harwin.com/products/M80-4003442> |

Pin-count differences are the only *documented* mis-mate protection available in
this family; see §2.4 for what that does and does not cover.

Screw ownership: the captive jackscrew lives in the **female** half and the
threaded insert in the **male** half, so the removable daughterboard carries the
screw and the carrier carries the insert. Confirmed from the two product
descriptions above; the mounting-side consequence is a mechanical-review item,
not a vendor claim.

### 2.2 Verified electrical and mechanical ratings

Sources: `C005` §3.1 for the series limits, and the `DRG-00796` customer
information sheet printed on the M80-400 drawing
(<https://content.harwin.com/asset/bae1069b-0a52-419a-b5f0-70f2163a47fb/DRG-00796-Technical-Drawing-Datasheet-M80-400-pdf.pdf>),
plus the product-page rating line.

| Field | Value | Status |
|---|---|---|
| Current, one contact only @25 °C | 3.3 A max | CONFIRMED (`C005` §3.1.1; product page repeats "3.3A max individual contact") |
| Current, one contact only @85 °C | 2.6 A max | CONFIRMED (`C005` §3.1.1) |
| Current, **all** contacts loaded @25 °C | 3.0 A max per contact | CONFIRMED (`C005` §3.1.1); product page "3A max simultaneous (25°C)" |
| Current, **all** contacts loaded @85 °C | 2.2 A max per contact | CONFIRMED (`C005` §3.1.1) |
| Working voltage | 120 V AC/DC (M80-400 sheet); 800 V DC or AC peak per `C005` §3.1.2 series line | CONFIRMED both, **discrepancy recorded** — the per-drawing sheet is the conservative figure and governs this part |
| Voltage proof | 360 V AC/DC (M80-400 sheet); 1200 V AC/DC peak per `C005` §3.1.2 | CONFIRMED both, same discrepancy note |
| Contact resistance | 20 mΩ max initial, 25 mΩ max after conditioning (`C005`); 25 mΩ max on the M80-400 sheet | CONFIRMED |
| Insulation resistance | 1000 MΩ min initial, 100 MΩ min hot after conditioning | CONFIRMED (`C005` §3.1.2) |
| Durability (mating cycles) | **500 operations**, standard signal contact | CONFIRMED (`C005`; M80-400 sheet "DURABILITY = 500 OPERATION") |
| Insertion force | 2.8 N max per contact (Ø0.5 mm gauge) | CONFIRMED (M80-400 sheet) |
| Withdrawal force | 0.2 N min per contact (Ø0.5 mm gauge) | CONFIRMED (M80-400 sheet) |
| Contact holding force | 10 N min | CONFIRMED (`C005`) |
| Vibration | 10 Hz–2000 Hz, 0.75 mm, 98 m/s² (10 G), 6 h; 20 G test also defined — **with jackscrews/latches fully utilized** | CONFIRMED (`C005` §2.1.4) |
| Shock / bump | Defined tests in `C005` §2.1.4, same retention condition | CONFIRMED |
| Operating temperature | −55 °C to +125 °C | CONFIRMED (product pages) |
| Mated height, male vertical THT ↔ female vertical THT | **7.30 mm** | CONFIRMED — Datamate J-Tek Mating Profiles table, <https://content.harwin.com/m/936bc956b12e9091/original/PC-DMJMATE-Catalog-page-Datamate-J-Tek-Mating-Profiles.pdf> |
| Mated-height tolerance | not stated (the profile table gives a bare 7.30, other cells carry "max") | **NOT PUBLISHED** — must be taken from `DRG-00796` / `DRG-01235` dimensioned views before any mechanical claim |
| Keying / polarization, radio A vs radio B vs S3 | one polarisation feature per connector; **no per-slot coding keys offered in this family**; physical differentiation therefore comes from position count only, **which is not proven mis-mate rejection** | CONFIRMED as the family's limit (`C005` §1) — the *absence* of coding options is a finding, not an assumption |
| Contact plating options | `01` 0.3 µm gold clip / tin–lead shell, `42` 0.3 µm gold clip / 100 % tin shell (selected: `…42`) | CONFIRMED (`DRG-00796` finish table) |
| Price, stock, lead time | not retrieved in this milestone | **NOT PUBLISHED** (out of scope here; a purchase gate, not a selection gate) |

### 2.3 Does the rating cover the load? — partly, and the gap is FS2's

The worst simultaneous-load figure for this pair is **2.2 A per contact at 85 °C**
with every contact loaded (confirmed above). An LR2021 ground-role radio draws on
the order of a few hundred mA on 3V3, so contact current is not the binding
constraint **for the radio rails**. Two things are explicitly *not* established
here:

1. The station's actual simultaneous-load budget (3V3 rails + any PA/boost path
   + USB VBUS if it is carried through a connector) has not been computed from
   the v2 schematic — that is FS2 work, and the current figure above is a vendor
   limit, not a design margin.
2. `C005`'s all-contacts-loaded derating is an ambient-temperature table; there
   is no local temperature-rise measurement for our stack, enclosure or airflow.
   **NOT TESTED.**

### 2.4 What this pair still does not prove

- **Radio A vs radio B mis-mate.** Position count separates 8+8 / 10+10 / 17+17,
  so a wrong-slot insertion is *mechanically impossible by contact count* — but
  two radios of the same position count would interchange, and this family offers
  no keyed variant to prevent it. The selection therefore relies on the 8+8 vs
  10+10 differentiation being kept in the schematic and the silkscreen, which is
  a discipline, not a vendor guarantee. Recorded as an **open** residual risk.
- **Reverse insertion.** Shrouded housing plus polarisation bar is confirmed by
  the family description; a physical mis-mate-rejection trial is **NOT TESTED**.
- **Mated-height tolerance and stack-up.** 7.30 mm nominal only; tolerance,
  daughterboard thickness, standoff choice and connector-body heights must be
  combined in CAD before FS3/FS5.
- **USB.** This family publishes no differential impedance, skew or crosstalk
  data. USB 2.0 full-speed through a 2 mm J-Tek pair is plausible and unproven;
  there is no evidence to support high-speed USB. Treat "no arbitrary header is
  presumed USB-safe" (interface spec) as still in force — a stackup-specific
  review plus real enumeration/traffic testing is required. **NOT TESTED.** The
  Harwin **HT019** report does not change this: it characterises the family only
  from 50 MHz up (insertion loss to 2 GHz) and on the L-Tek latched part
  (`M80-8671005`/`M80-8871005`), so it is off-band for the S3's Full-Speed
  (12 Mbps) link and does not test the selected J-Tek pair. See the
  [USB interconnect decision](USB-INTERCONNECT-DECISION.md) (FS2/FS4).
- **Retention load under cable pull.** Vendor states the jackscrews are required
  for its vibration/shock severity; it publishes no mated pull-out load for our
  cable dress. **NOT PUBLISHED / NOT TESTED.**
- **RF.** Unchanged: antenna coax attaches at the module, no RF on our laminate.
  Mated height and the extra connector pair change ground geometry and cable
  dress, so desense/emissions revalidation remains mandatory (interface spec).

## 3. Does the S3 controller need a distinct connector? — Yes, at 17+17

Rationale, from the interface spec's S3 net list: S3 sees both radio buses, both
control groups, `MCU_EN`, `USB_DP/DN`, `REG_PG`, `PPS_IN`, `I2C_SCL/SDA` — about
25 logical nets before any ground allocation. Two consequences:

1. **Contact count forces a bigger connector.** 16 contacts cannot carry it. 34
   contacts (17+17) leaves room for multiple ground returns interleaved with the
   two SPI buses and USB, which the spec requires.
2. **Distinctness comes from the position count, and that is a weaker guarantee
   than it sounds.** 17+17 shares no position count with 8+8 or 10+10, so a
   *fully seated* S3 carrier cannot mate a radio header. But **differing counts
   do not by themselves prevent partial or offset engagement, and do not exclude
   electrical contact before mechanical rejection** — this family offers no
   coding keys, so there is no positive keyed differentiation. The family's
   absence of coding options is a finding (`C005` §1), not a solved problem: a
   physical mis-mate-rejection trial is required at FS5, and an electrical or
   mechanical interlock (or an accept-and-detect scheme) must be chosen and
   recorded before this can be called differentiation.

Cost of the choice: three distinct part numbers per side instead of one, and a
7.30 mm standoff everywhere. Both are acceptable against the alternative — a
0.4 mm-pitch mezzanine (e.g. Hirose DF40) is rejected on numbers, not on taste:
**0.3 A rated current, 30 mating cycles, retention tabs only** (Hirose DF40
series catalog, <https://d2qw0p81eo8a95.cloudfront.net/download/DF40_datasheet.pdf>).
Thirty cycles is not a field-service connector.

## 4. 2.54 mm families evaluated first — and why none was selected

| Family / exact part | Retention | Keying | Cycles | Current | Verdict |
|---|---|---|---|---|---|
| Samtec `SSW`/`SSQ` socket + `TSW` header, e.g. `SSW-110-01-G-S` ↔ `TSW-110-07-G-S` | none — friction only (locking lead `-LL` is a PCB-tail feature, not a mating latch) | optional "Polarized (Specify XXX as position number)" = a filled position, only on the socket | **100 max cycles with 10 µ" Au** (*catalogue* `Max Cycles`) — **note the conflict: the SSW/TSW product spec sheet reports durability `EIA-364-09C 1000 cycles Pass`.** The catalogue limit is the one used here, conservatively; the two Samtec documents disagree and the datasheet that governs is not established | 4.7 A/pin (2 pins powered) SSW/TSM, 6.3 A SSQ/TSW | **REJECTED**: no retention independent of contact friction — the product spec sheet §4.8 recommends **board-to-board standoffs or jackscrew standoffs** as an *additional* mechanical connection, which is an admission that the contact system alone does not provide it. Cycle count is **not** the disqualifier (100 catalogue vs 1000 spec-sheet). Sources: <https://suddendocs.samtec.com/catalog_english/ssw_th.pdf>, <https://suddendocs.samtec.com/productspecs/tsw-sxx.pdf>, <https://www.samtec.com/products/tsw-110-07-g-s> |
| Harwin `M20` 2.54 mm (e.g. `M20-7830642` receptacle) | family text offers "latched versions" of plug mouldings, but the latched board-to-board order code and its mated height were **not** located | product page states **"Polarised: No"** for the plain receptacle; polarisation is an order option, not universal | 300 operations (gold), 50 (tin) | 3 A max per contact | **NOT SELECTABLE ON EVIDENCE**: lifecycle and ratings are fine, but the exact latched mating pair + mated height + keying proof are unverified. Kept as the named fallback if J-Tek fails mechanical review. Sources: `C00116` <https://media.digikey.com/pdf/Data%20Sheets/Harwin%20PDFs/M20_Series_Spec.pdf>, <https://www.harwin.com/products/M20-7830642> |
| Samtec `IPL1` (2.54 mm shrouded box header, keyed `-K`, latching) | yes — latch for a cable housing | yes, keyed polarization option | not retrieved | 3.8 A @95 °C | **REJECTED for this use**: it is a wire-to-board header whose mating half is a cable connector (Mini Mate), so it cannot join two PCBs without a cable. Source: <https://www.samtec.com/products/ipl1-110-01-s-d-k> |

The instruction not to assume commodity unshrouded headers are retained was
correct: none of the 2.54 mm options above is both shrouded/keyed **and**
positively retained **and** rated for the service cycle count in one documented
pair.

## 5. Unresolved findings (blocking, in priority order)

1. Mated-height **tolerance** and the full 3-D stack (both connector bodies,
   daughterboard thickness, standoffs, screw head clearance) — read the
   dimensioned views on `DRG-00796` / `DRG-01235`, then CAD. Not a page figure.
2. Radio A ↔ radio B physical non-interchangeability: only position count
   separates them; decide whether that is acceptable or whether a keyed
   alternative family must be re-evaluated. **Design decision, not yet taken.**
3. Mated pull-out / cable-pull retention load and a mis-mate rejection trial —
   **NOT TESTED**, FS5.
4. USB feasibility through this pair (impedance, skew, return path) — **NOT
   TESTED**, FS2/FS4. Decision record: [USB interconnect decision](USB-INTERCONNECT-DECISION.md).
5. Local temperature rise with 3V3 + USB loads in the actual enclosure —
   **NOT TESTED**, FS6.
6. Availability, price, MOQ and lead time for `M80-5101642` / `M80-5102042` /
   `M80-5103442` and their female halves — not retrieved here; purchase is not
   authorized.

Until items 1–4 close, FS1 stays **PARTIAL**, and placement/routing stay blocked.

## 6. Reproduction

```sh
cd /home/c08r4d0r/worktrees/balloon-fieldswap
python3 scripts/param_ssot_check.py
python3 -m pytest tests/test_base_station_v2_lr2021.py tests/test_base_station_v2_drev.py -q
python3 -m pytest tests/test_adr_numbering.py -q
git diff --check
```

Every URL in §2.1–§4 was fetched on 2026-12-25 and the quoted strings are copied
from those documents. No figure in this file was derived, scaled or remembered.
