# Pico-Balloon Tracker & E80 Range Test Bench

**A pico-balloon relay system: balloons acting as a bent pipe between base stations.**

## Receive first: QO-100 and balloon paths

**PROPOSED wiring, not built or order-ready hardware.** The accepted progression is
local QO-100 reception first; any transmit experiment is separate and **not approved
or implemented**. The host (Banana Pi or computer) joins these independent paths:

[![Receive-first topology: local RX, separate balloon controls and gated future TX](figures/receive-first-topology.png)](figures/receive-first-topology.svg)

*Proposed wiring for the accepted receive-first direction, not tested hardware.
Solid lines: proposed RX/data; amber: LNB DC only; dashed: pending or gated.*

![3D perspective concept of a fixed dish, open station enclosure, router, separate Yagi tracker, balloons and distant GEO inset](figures/station-concept.png)

**Concept render — not a photograph; not to scale; hardware unverified.**
Reused concepts: host/router and separate balloon radio/tracker roles. Proposed:
local dish/LNB/injector/SDR receiver. Exact parts, enclosure and mechanics are
illustrative, not CAD-qualified. The SDR is drawn exploded above the enclosure
(badge 02a) so its seat stays visible; use the topology above for wiring, not
the scene. The GEO inset is deliberately separate; distances are compressed and
no balloon-to-satellite link is implied.
[Sources, reproduction commands, hashes and review limits](docs/visuals/README.md).


- **Local RX:** the LNB downconverts roughly 10.49 GHz. With a 9.75 GHz LO,
  10.4895–10.4900 GHz becomes **739.5–740 MHz IF**; choose an SDR covering that
  range. No 10 GHz SDR or custom PCB is needed for the initial receiver. Verify
  LNB supply, stability, polarisation, SDR input limits and DC isolation before
  connecting; do not assume the SDR's own bias tee can power the LNB.
- **Balloon path:** remains separate from satellite reception. LR2021 cannot
  directly receive 10.49 GHz; downconversion can bring a signal into its tuning
  range, but decoding also depends on modulation, bandwidth and stability and is
  **unverified**. The first practical QO-100 receiver is the USB SDR, not a claim
  that LR2021 cannot support any narrowband mode. Existing balloon LoRa/FLRC
  waveforms are not eligible QO-100 NB waveforms.
- **TX boundary:** a receive LNB does not transmit. A future uplink needs its own
  compatible hardware, waveform, licensing and operator-rule review. Low-rate
  public coordination/discovery is technically plausible, not permission for
  automated discovery, encrypted transport or a commercial Internet gateway.
- **Remote RX:** [BATC WebSDR](https://eshail.batc.org.uk/nb/) is an
  Internet-dependent alternative, not validation of the local receive chain.
  Observing a separately permitted future TX experiment there can be useful;
  it grants no TX permission now and does not by itself qualify required monitoring.

| Path | What it can support / what it does not establish |
|---|---|
| Local QO-100 RX | Accepted receive-first direction; exact LNB/SDR selection and bench verification remain open. With a 9.75 GHz LNB LO, the NB IF is 739.5–740 MHz. Reception rules require site-specific assessment. |
| Internet WebSDR | Remote observation depends on Internet access and someone else's receiver; it is **not our own radio reception**. |
| Future QO-100 TX / coordination | Proposal only: waveform, hardware, licence and operator approval are separate gates. NB signals must be **≤2.7 kHz** (some segments narrower); this is **not a high-rate FLRC/FIPS gateway**. Gateway/relaying restrictions apply; no encrypted or commercial gateway authority is inferred. |
| Balloon relay | Separate developmental radio path; no ready service or end-to-end throughput promise. |
| Coverage / availability | QO-100's GEO footprint is **not global**; line of sight and station/service availability matter. **No always-on guarantee.** |

See the [receive-first acceptance gates](docs/analysis/QO100-RECEIVE-FIRST.md) for
evidence still required; the receive-first direction is accepted, not bench verified.

### Bench receivers already owned — where each one fits

Two options are already on hand. Neither is committed to this design; the selection
still depends on part identification and a cabled test.

| Equipment | Verified capability | Role in this project |
|---|---|---|
| **USB SDR** (RTL-SDR class) | Coverage to be confirmed from the actual unit's model label | **Preferred first QO-100 receiver.** Receives the ~739.5 MHz IF directly, so no second downconverter is needed. Simplest path to a first spectrum and first decoded signal. |
| **Red Pitaya STEMlab 125-10** | 2 × 10-bit ADC **and** DAC at 125 MS/s, **DC–50 MHz** analogue bandwidth, 1 MΩ / 10 pF input impedance, ±1 V (LV) or ±20 V (HV) range, 1 Gbit Ethernet. [Vendor documentation](https://redpitaya.readthedocs.io/en/latest/developerGuide/hardware/ORIG_GEN/125-10/top.html) — **discontinued** product. | **Modem development and transmit experiments.** Its DAC can synthesise a narrowband waveform; its ADC can receive one. It cannot reach 739.5 MHz or 2.4 GHz directly, so either direction needs an external frequency converter. |

What follows from the 125-10's measured limits:

- **DC–50 MHz only.** The LNB's ~739.5 MHz IF must be downconverted *again* into
  that window — extra hardware the USB SDR does not need.
- **1 MΩ input, not 50 Ω.** The SMA connectors do not make it a 50 Ω receiver port.
  Match and level-check deliberately; ±1 V full scale is easy to exceed.
- **Discontinued.** No assumption that an off-the-shelf SDR FPGA image written for
  the 125-14 runs unchanged. Verify software support for this exact board first.
- **10-bit resolution** reduces dynamic range, not the ability to demodulate a
  narrowband signal. Strong-signal overload and filtering matter more.

**Reuse the supported software before writing any FPGA modem.** Qualify a known
waveform through a safely attenuated cable first; an antenna and a converter come
after that works.

**Electrical safety, both receivers:** never connect LNB supply voltage to a
receiver input. Use a protected injector with a DC-blocked receiver port. Do not
assume a USB SDR's bias tee can power an LNB — most cannot, and some cannot survive
the attempt.

Decision and next steps: [ADR-159 receive-first amendment](docs/adr/159-base-station-is-a-radio-modem.md#accepted-amendment--2026-12-10-receive-first-qo-100-path),
[hardware delivery roadmap](docs/analysis/HARDWARE-DELIVERY-ROADMAP.md), and
[AMSAT-DL NB operating guidelines](https://amsat-dl.org/en/p4-a-nb-transponder-bandplan-and-operating-guidelines/).

## Architecture, artifacts and readiness

| Evidence layer | What is established |
|---|---|
| Architecture chosen | **ESP32-S3-WROOM-1U** for new fleet designs ([ADR-155](docs/adr/155-esp32-s3-is-the-fleet-mcu.md)); C3/RP2040 bench hardware below is historical, not the new fleet MCU. |
| PCB implemented | **No canonical current PCB is established.** Two distinct v11 hub candidates exist (`tracker/hardware/hub_board_v11_stage1.kicad_pcb`, `docs/analysis/bulk-route-20261107/v11-dbp2-spec.kicad_pcb`); no schematic/pinmap/board parity is proven for either. The base-station placement/schematic files still contain RP2040, superseded by ADR-155. See [README audit](docs/visuals/README-AUDIT.md) for per-product evidence and SHA256 values. |
| Netlist exists (unrouted) | `tracker/hardware/base_station/base_station_v2.net` — 25 components: ESP32-S3-WROOM-1U, two LR2021 sites (433 MHz receive, 2.45 GHz transmit), 9–18 V input. A **netlist**, not a PCB: no routed base-station v2 board exists. |
| Physical boards received | Builder-reported partially populated **v10** batch below; not evidence that v11 or the chosen base-station architecture was manufactured. |
| Verified readiness | Bring-up, radio operation and flight qualification for the received batch remain unverified. See [delivery gates](docs/analysis/HARDWARE-DELIVERY-ROADMAP.md). |

### Photographs and board imagery — what is genuine

- **Genuine hardware photograph:** only the builder-supplied
  [v10 arrival photo](docs/boards/arrival-v10.jpg) (five partially populated
  boards, received 24 Nov 2026). Provenance: supplied by the builder and
  committed as-is; it shows assembly, not electrical qualification.
- **No genuine photograph of the whole setup exists** in this repository — no
  image of an assembled ground station with dish, LNB, injector, SDR, host,
  router and balloon tracker together. The concept render at the top of this
  README says so in its caption and must not be used as such a photograph. No
  third-party equipment photo has been relabelled as our station.
- **Latest board geometry, honestly labelled:** the measured footprint figure
  below is generated from the current v11 stage-1 board file with `pcbnew` — it
  shows placement only. It is **not** a routed board, not a 3D assembly and not
  order-ready. Older v9 renders remain archived in `docs/boards/` and are not
  presented as current.

![Arrived prototype boards: reverse side above, populated front below](docs/boards/arrival-v10.jpg)

*Builder-supplied arrival photograph of the received v10 batch — five partially
populated boards, 24 Nov 2026. Assembly only: not electrical qualification, not
flight readiness. The only genuine hardware photograph in this repository.*

### Board renders — v9 generation, archived

These are KiCad renders of the **v9** boards. They are kept because they show the
routing work that was done on that generation; they are **not** the current
candidate and must not be read as a statement about v11, which has no board file.
Every count below is read from the board at generation time
(`tracker/hardware/make_board_gallery.py`).

| board | render |
|---|---|
| **hub v9** — flight hub, 4 wing sockets, SX1280 FLRC, GNSS, solar harvester<br>59 footprints · 59/59 nets routed · 991 tracks · 290 vias · 70.0×70.0 mm | ![hub v9 render](docs/boards/hub-v9.png) |
| **wing v9** — solar array + cut driver + hub tab<br>15 footprints · 4/6 nets routed · 20 tracks · 8 vias · 184.0×25.0 mm | ![wing v9 render](docs/boards/wing-v9.png) |
| **base station** — ground station, SIM7600E-H LTE Cat 4, FLRC link to the hub<br>44 footprints · **0/44 nets routed** · 70.0×50.0 mm | ![base station render](docs/boards/base-station.png) |

*Archived v9 generation. The base station render is an unrouted placement
(0/44 nets), and the wing carries 2 unrouted nets — neither is a finished board.
Full gallery with hashes and per-board notes: [`docs/boards/GALLERY.md`](docs/boards/GALLERY.md).*

![Measured v11 stage-1 footprint geometry — placement only, not routing or fabrication sign-off](docs/analysis/figures/hub-v11-measured-layout.png)

*49 footprints, 72.1 × 80.1 mm outline, 53 % courtyard union. Every part is drawn
from `pcbnew` bounding boxes, because the 3D render omits U2 and U_E28 entirely
(see [the figure's method](docs/analysis/hub-layout-figure.md)). The recorded
native DRC on this file is **81 unconnected items and 18 copper-edge
violations** — an open routing backlog, not a released board
([V11-VERDICT](docs/analysis/V11-VERDICT.md)).*

### How these current facts were verified

Every claim above that has a number, a package name or a file path was checked
against the tree, not carried over. The audit trail with one row per claim lives
in [`docs/analysis/readme-fact-audit-20261210/AUDIT.md`](docs/analysis/readme-fact-audit-20261210/AUDIT.md);
the reproducible commands are:

```bash
git ls-remote --heads origin                      # no feat/2g4-sweep branch exists
dpkg -S /usr/bin/arm-none-eabi-gcc                # package is gcc-arm-none-eabi
grep -c '(comp (ref' tracker/hardware/base_station/base_station_v2.net   # 25 components
find hardware -name '*.kicad_pcb'                 # empty: boards live in tracker/hardware/
python3 scripts/param_ssot_check.py               # fail-closed parameter registry
python3 docs/visuals/check_visuals.py             # README links, image hashes, topology
```

Board counts come from `pcbnew` on the committed files:

```bash
/usr/bin/python3 - <<'PY'
import pcbnew
b = pcbnew.LoadBoard('tracker/hardware/hub_board_v11_stage1.kicad_pcb')
print(len(b.GetFootprints()), len(b.GetTracks()))          # 49 782
print(b.GetConnectivity().GetUnconnectedCount(False))      # 81
PY
```

The legacy base-station placement measures 44 footprints and **0** tracks, and
still contains an `RP2040-QFN-56` footprint — so it is not the ESP32-S3 v2
design, and the `_v2` in its filename does not mean otherwise.

Two claims are deliberately recorded as **open**, not resolved: the E28
SX1280/SX1281 chip identity, and which v11 candidate (if either) is canonical.
Neither is presented as settled above.

## Received v10 batch — builder report, 24 November 2026

**Five partially populated boards have arrived, as reported by the builder. These are prototypes, not flight-qualified hardware.**

- The F33 LR2021 module fits mechanically; electrical operation has not yet been verified on the arrived boards.
- The builder reports that the small LR2021 modules do **not** fit the U3/U_C sites. Footprint identification and a mounting solution remain open; do not force-fit or buy replacements from the historical BOM alone.
- Powered ESP32 bring-up, radio operation and flight readiness remain unverified for this batch.
- The intended minimum relay population is **one high-power F33 LR2021 transmitter plus one low-power LR2021 receiver**, with the MCU and required power/support components. GPS, barometer, 2.4 GHz ranging and the additional radio are optional.
- **Ranging module identity is unresolved.** The `E28-2G4M27S` we hold is described as **SX1281** by EBYTE's product page and family table but as **SX1280** three times in its own user manual; only the SX1280 has ranging. Treat "SX1280 ranging" as unconfirmed until [the chip-identity open item](docs/OPEN-ITEMS-E28-CHIP-IDENTITY.md) closes — it is not an automatic part choice, and the exact station assembly that carries it is still undetermined.
- **2.4 GHz is one exclusive slot, not several radios at once.** At most one 2.4 GHz radio may transmit or receive at any instant — this covers ranging against the LR2021 links too (`docs/fab/V9-RADIO-SLOT-CONSOLIDATION.md`, R7). 433 MHz and 2.4 GHz may run together.
- Historical documents below describe earlier design states. Their quantities, routing counts and readiness statements are not acceptance evidence for the delivered batch; the manufactured archive still needs reconciliation with the received hardware.

[Historical arrival photograph of the received v10 batch](docs/boards/arrival-v10.jpg)

*Builder-supplied arrival photograph; visible assembly is not evidence of electrical or flight qualification.*

### Historical production-cost figures

**Cost correction:** the $35 allowance below priced two low-power LoRa2021 modules
at $12 each and one LoRa1280 at $11. It **omitted the F33 transmitter** required by
our minimum relay. PCB/assembly fees are approximate, and the model's 23-joint
allowance counts placements rather than actual solder joints. Do not use its
“FULL” curve as a complete relay price or a maximum-population quotation.

These existing v10 plots are **historical model outputs, not current supplier quotes**. The word “live” inside the figures refers to pricing fetched when they were generated, not continuously refreshed prices.

![Historical v10 unit and batch cost curves](docs/analysis/bulk-route-20261107/assets/cost-curves.png)

**Scope:** assembler-only versus assembler plus a flat approximately **US$35 per board** hand-fit allowance. “FULL” is the model's label, **not proof that every optional component is included**. This is not yet a comparison of the two-radio minimum against a fully populated build. Hand-fit quantity discounts are not modeled; inclusion of shipping, taxes and hand-assembly labor is unverified. The plotted full-board estimates are $47.66 at 10 boards, $41.95 at 100 and $41.60 at 200.

![Historical v10 assembler-side component and fee breakdown](docs/analysis/bulk-route-20261107/assets/board-cost-scaling.png)

**Scope:** JLC-side components, assembly fees and bare PCB only; the separate hand-fit radio costs are excluded. The minimum/maximum population comparison and verified hand-solder shopping list are still outstanding.

---

The [historical relay-system illustration](docs/boards/system-diagram.png)
is retained as an archive, not a current hardware rendering. Current proposed
station roles are shown at the top of this README. Do not infer present radio
population, MCU, cellular modem or qualified throughput from the older image.

**This README has two parts.** The relay system (below) is the current programme. The E80-STM32 range
test bench further down is the bench instrumentation used to characterise the radio link.

---

## 💬 Discussion & community

Questions, design review and build reports are welcome in the **Pico-Balloon Signal group**:

**https://signal.group/#CJQKIPXPvMIsyJiDb-IwW7FDIM21SUhsRrSs1VqZI30MCaenEhDGbhyyJSvjaXNYMcUDeXGj**

Signal is used deliberately: it needs only a phone number (no email, no account to create) and the
group is end-to-end encrypted, which suits a hardware project where measurements and part choices get
discussed before anything is public. If the invite link has expired, open an issue and ask for a
fresh one.

*New here?* Start with **Architecture, artifacts and readiness** above and the
linked delivery gates. The fabrication review below is historical; it is not
proof that the received boards or current designs are ready to fly.

---

## 🛰 The relay system

### Board status and historical gallery

The [v9 gallery](docs/boards/GALLERY.md) is a **historical snapshot**, not the
current product gallery. Its hub, wing and base-station pictures and routing
counts must not be used as evidence for v10 boards received, v11 source, or the
ESP32-S3 base-station redesign. Canonical per-product source hashes and matching
current renders still need reconciliation; see the [README audit](docs/visuals/README-AUDIT.md).

### Start here by goal

| I want to… | read |
|---|---|
| see the fabrication questions we are asking a fab | [`docs/fab/JLC-QUERY-DRAFT-MESSAGE.md`](docs/fab/JLC-QUERY-DRAFT-MESSAGE.md) |
| see the fab-review reading order | [`docs/fab/README.md`](docs/fab/README.md) |
| see where every gate stands | [`docs/fab/GATE-RESULTS.md`](docs/fab/GATE-RESULTS.md) |
| see what is still missing | [`docs/fab/ASTRA-GAP-ANALYSIS.md`](docs/fab/ASTRA-GAP-ANALYSIS.md) |
| see per-board renders + measured state | [`docs/boards/GALLERY.md`](docs/boards/GALLERY.md) |
| read the wing interface decision record | [`docs/adr/046-wing-board-interface.md`](docs/adr/046-wing-board-interface.md) |
| check how the current-claim numbers were verified | [README fact audit, 10 Dec 2026](docs/analysis/readme-fact-audit-20261210/AUDIT.md) |

### ⚠️ Historical fabrication review (v9-era artifacts)

**Historical review only; not current release evidence. Not fit to order.**
The following old artifact-specific findings require fresh reconciliation; they
are not a current fleet status report:

- **`U1.41`** — the radio's exposed ground pad ~~**has no net** (pad-number mismatch)~~ — **CORRECTED
  2026-10-17:** measured, `U1`'s 13 pads numbered `41` are **all on `GND`** (thermal-via array, correct
  by design) and its 9 unnamed pads are `F.Paste`-only stencil apertures. Not a defect. Owning record:
  [`docs/fab/U1-FOOTPRINT-DIAGNOSIS.md`](docs/fab/U1-FOOTPRINT-DIAGNOSIS.md)
- **ERC: 20 errors** — incl. 12 floating `U_CUT1–4` pins; **parity passes**, so the board has not drifted
- **DRC: 16 errors — all 16 are the intentional `J_W*` edge lands. Zero real electrical errors.** The 137
  warnings are silkscreen or library metadata
- **Wing joint geometry is OPEN** (ADR-046 §4.2.1) — so the interface drawing is **held**
- **Base station: 0 of 44 nets routed**, no editable schematic

### Generate the artefacts

```bash
python3 tracker/hardware/make_board_gallery.py      # renders + the measured table
python3 tracker/hardware/make_system_diagram.py     # the diagram above
bash    tracker/hardware/run_erc.sh                 # ERC + schematic-to-board parity
bash    tracker/hardware/fab_grade.sh tracker/hardware/hub_board_v9.kicad_pcb tracker/hardware/output/fabgrade
~/venvs/kicad/bin/python tracker/hardware/tests/test_netlist_integrity.py
```

All three gates are recorded in [`docs/fab/GATE-RESULTS.md`](docs/fab/GATE-RESULTS.md).

### Visual review — how artefacts are checked here

A visual consultant (`gpt-6-astra`) reviews every generated diagram before it is committed:

```bash
python3 tracker/hardware/ask_astra.py --review artefact.png --out review.md
```

**This is not decoration.** It has caught two architecture errors in the system diagram alone — a
one-base-station topology that could not depict a relay, and a wiring path that drew the direct
ground-to-ground link its own label denied. Both survived reading the generator code. See
[`docs/fab/reviews/`](docs/fab/reviews/).

**Regenerate before reviewing.** Reviewing a stale render is reviewing a file that no longer exists.

---

### CI and quality gates — what actually runs

Every push and pull request to `master` runs four workflows in
`.github/workflows/`. None of them flashes a board, keys a radio or spends money.

| Workflow | Job | What it proves |
|---|---|---|
| `test.yml` | `test` | Root pytest suite without native KiCad suites; THT solder-access gate + its self-test; power-budget bookkeeping; staged regulator/diode controls (23 cases, asserted count, skips rejected) |
| `test.yml` | `prestretch-readiness` | `check_prestretch_readiness.py` plus 21 real commit/release refusal controls — a declaration that hardware is **not** release-approved |
| `ci-host-tests.yml` | `host-tests` | Seven C/C++ suites: `nostr_store` (7), relay-pipeline (12), payment-proto (133), tollgate (~350, 13 binaries), ehash-relay (65), stratorelay (11), UART telemetry protocol (115), plus FLRC BT0.5 parity |
| `ci-host-tests.yml` | `pcb-pipeline` | KiCad 9 + `kicad-symbols` on `ubuntu-24.04`: PCB pipeline gates, v10 connectivity (10 cases, **0 skips allowed**), wing export, THT solder access, regulator pin-map vs TI SLVSAM2E (6 cases), RF port connectivity gate with PASS/FAIL/REFUSE controls, SCH-GATES |
| `paid-transit.yml` | — | Only triggers on `experiments/paid-transit/**` changes |

Two design rules in these workflows are worth knowing, because they are the
reason a green tick here is worth something:

- **A skip is a failure, not a pass.** The `pcb-pipeline` job parses its own JUnit
  XML and refuses if a case was skipped — otherwise a runner without `pcbnew`
  would "pass" by testing nothing. Same for the THT and regulator gates.
- **A gate must print why it refused.** Failure paths keep the tail of a wrapped
  subprocess's stderr, because a bare `exit=1/1` once cost five CI round trips
  before the real cause (`FileNotFoundError: .../Mechanical.kicad_sym`) appeared.

Status on this documentation change: `host-tests`, `pcb-pipeline`, `test` and
`prestretch-readiness` all **pass** on head `a08a349b` — evidence links are on
PR #809, not asserted from memory here.

**What a green CI run does not prove.** It does not establish native DRC/ERC
cleanliness (the v11 DRC backlog is recorded, not gated), board-to-schematic
parity, RF operation, power-up safety or flight readiness. The suite also carries
pre-existing failures on `master` — see the Development & Testing section.

---

## 🧪 E80-STM32 range test bench

The **historical E80-STM32 bench firmware** supports distributed LoRa/FLRC
range experiments. It is separate from the chosen ESP32-S3 fleet architecture.
The commands below are legacy bench instructions, not current flight-readiness
or a promise that an arbitrary pair of boards will work without qualification.

---

## ⚡ Getting Started

```bash
git clone https://github.com/felixfelix-bot/balloon-fresh.git
cd balloon-fresh/firmware/e80-stm32-bench

# One-time: flash the board (needs both USB cables connected)
make flash

# On the TX machine:
make tx

# On the RX machine (within 4 minutes of `make tx`):
make rx

# After both finish, merge logs:
make range-merge RX=rx-log.csv TX=tx-log.csv
```

**That's it.** The system auto-detects serial ports, computes a synchronised
start time (T0), beeps a countdown, and writes results to CSV.

> **Want the minimal package?** Download the pre-built
> [range-test ZIP](https://github.com/felixfelix-bot/balloon-fresh/releases) — contains only the files you need to
> flash + run TX/RX. See [Part 4](#4-minimal-range-test-zip) below.

---

## 📋 Table of Contents

| # | Section |
|---|---------|
| 1 | [What is this repo?](#1-what-is-this-repo) |
| 2 | [Hardware Requirements](#2-hardware-requirements) |
| 3 | [Quick Start (Linux / macOS / Windows)](#3-quick-start) |
| 4 | [Minimal Range-Test ZIP](#4-minimal-range-test-zip) |
| 5 | [Repository Structure](#5-repository-structure) |
| 6 | [Key Documentation](#6-key-documentation) |
| 7 | [Tools Reference](#7-tools-reference) |
| 8 | [Config Presets](#8-config-presets) |
| 9 | [Development & Testing](#9-development--testing) |
| 10 | [Hardware](#10-hardware) |

---

## 1. What is this repo?

This repository hosts **two related projects**:

1. **Pico-Balloon Tracker** — Developmental relay programme with the
   **ESP32-S3-WROOM-1U** chosen for new fleet designs (ADR-155) and LR2021
   radio paths. Part population, power and flight qualification remain gated;
   historical weight and antenna concepts below are not verified performance.

2. **E80 Range Test Bench** — A STM32F103C8T6 based firmware (`firmware/e80-stm32-bench/`)
   for the E80-900MBL-02 board, used for distributed LoRa/FLRC range
   testing.  Measures PER, RSSI, SNR, and bit error rate across modulation
   schemes at various distances.  Two boards act as TX/RX, each connected
   to a separate computer.  Role is set at runtime — boards are
   interchangeable.

---

## 2. Hardware Requirements

| Item | Qty | Notes |
|------|-----|-------|
| E80-900MBL-02 board | 2 | One per machine. Boards are interchangeable (TX/RX is software-selected). |
| Computer (laptop/mini PC) | 2 | One per board. Linux, macOS, or Windows. |
| USB cables | 2 per board | CH340 USB-serial (data) + CMSIS-DAP/Pico SWD probe (debug). Both required. |
| Phone with GPS | 1 (opt.) | For distance measurement. Any app that exports GPX/KML. |

### E80 Board Anatomy

- **STM32F103C8** — microcontroller (64 KB flash / 20 KB RAM)
- **LR2021** — Semtech LoRa Gen 4 radio (supports LoRa + FLRC)
- **CH340** — USB-serial chip for host communication
- **Raspberry Pi Pico** (CMSIS-DAP) — SWD probe for flashing + board reset

### Historical C3 tracker concept (not current fleet BOM)

| Component | Spec |
|-----------|------|
| MCU | ESP32-C3 (ESP-C3-12F / XIAO ESP32C3) |
| LoRa | Semtech LR2021 (Gen 4) / LR1121 (Gen 3 alt.) |
| PA/LNA | Skyworks SKY66112-11 (+22 dBm TX, +14 dB LNA RX) |
| Antennas | 4× PCB-Yagi + SP4T switch (lighthouse mode) |
| Power | 12× solar cells → BAT54 → 2× 3.3 F supercaps → TPS7A02 LDO |
| Sensor | BMP280 (pressure/temperature) |
| Target weight | <15 g |

---

## 3. Quick Start

### Linux

```bash
# Install toolchain
# `gcc-arm-none-eabi` is the Ubuntu/Debian package name; `arm-none-eabi-gcc`
# is the compiler binary it installs, not an installable package.
sudo apt install cmake gcc-arm-none-eabi openocd python3 python3-venv
python3 -m venv ~/venvs/balloon-bench
source ~/venvs/balloon-bench/bin/activate
python3 -m pip install pyserial pytest

# Clone & build
git clone https://github.com/felixfelix-bot/balloon-fresh.git
cd balloon-fresh/firmware/e80-stm32-bench

# Add user to dialout group (needed for serial port access)
sudo usermod -aG dialout "$USER"
# Log out and back in, or: newgrp dialout

# Flash firmware (first time only — both USB cables connected)
make flash
```

### macOS

```bash
# Install toolchain
brew install cmake gcc-arm-embedded openocd python3
python3 -m venv ~/venvs/balloon-bench
source ~/venvs/balloon-bench/bin/activate
python3 -m pip install pyserial pytest

# Clone & build
git clone https://github.com/felixfelix-bot/balloon-fresh.git
cd balloon-fresh/firmware/e80-stm32-bench

make flash
```

### Windows

1. Install [STM32CubeIDE](https://www.st.com/en/development-tools/stm32cubeide.html)
   or a standalone `arm-none-eabi-gcc` toolchain.
2. Install [OpenOCD](https://gnutoolchains.com/arm-eabi/openocd/).
3. Install [Python 3](https://www.python.org/downloads/) + `pip install pyserial`.
4. Clone the repo, open a terminal (Git Bash or PowerShell) in
   `firmware/e80-stm32-bench/`.
5. Run `make flash`.

### Running a Test

```bash
# On TX machine:
make tx

# On RX machine (within 4 minutes of make tx):
make rx

# After both finish (either machine):
make range-merge RX=rx-log.csv TX=tx-log.csv
```

> For full instructions including flashing details, serial port detection,
> GPS stitching, and troubleshooting, see the
> **[E80 Range Test Operator Guide](firmware/e80-stm32-bench/docs/RANGE-TEST-GUIDE.md)**.

---

## 4. Minimal Range-Test ZIP

For operators who just want the files needed to flash + run TX/RX without
cloning the whole repo:

**Download:** See [GitHub Releases](https://github.com/felixfelix-bot/balloon-fresh/releases) for `e80-range-test-*.zip`.

**Build your own:**

```bash
cd firmware/e80-stm32-bench
bash tools/create-range-test-zip.sh
# Output: e80-range-test-<sha7>.zip
```

The ZIP contains:

| Path | Description |
|------|-------------|
| `Makefile` | Convenience targets (flash, tx, rx, merge) |
| `CMakeLists.txt` | Firmware build config |
| `cmake/` | Toolchain file (arm-none-eabi) |
| `ld/` | Linker scripts (STM32F103C8) |
| `src/` | Firmware source code |
| `third_party/` | STM32 HAL + Semtech LR2021 driver |
| `tools/e80_bench_ctl.py` | Board controller — TX/RX, PER bench |
| `tools/e80_detect.py` | Auto-detect board serial port |
| `tools/gps_stitch.py` | Stitch GPS track onto RX packet log |
| `tools/merge_csvs.py` | Merge TX + RX logs into PER report |
| `tools/countdown.py` | Countdown timer with beeps |
| `configs/outdoor-10.json` | The **only** preset staged — `envelope-4cfg-max.json` is in the repo but not in this ZIP |
| `docs/RANGE-TEST-GUIDE.md` | Full operator guide |
| `README-RANGE-TEST.txt` | Quick start card, generated by the builder |

Verified by unzipping a locally built archive (11 files + `src/` and `third_party/` trees).

---

## 5. Repository Structure

```
balloon-fresh/
├── firmware/
│   ├── e80-stm32-bench/          # E80 STM32 range test firmware
│   │   ├── Makefile              # Flash, tx, rx, merge targets
│   │   ├── CMakeLists.txt        # Firmware build config
│   │   ├── src/                  # Firmware source (bench, radio, console)
│   │   ├── tools/                # Python tools (comms, GPS, CSV, sweep)
│   │   ├── cmake/                # ARM cross-compile toolchain
│   │   ├── ld/                   # STM32 linker scripts
│   │   ├── third_party/          # STM32 HAL + Semtech LR2021 driver
│   │   ├── docs/                 # RANGE-TEST-GUIDE, flashing, timing analysis
│   │   ├── tests/                # Host-side unit tests (C unit + pytest)
│   │   └── FLASHING.md           # Flashing procedures
│   ├── esp32-c3-flrc/            # ESP32-C3 FLRC bench firmware
│   ├── esp32-bootsel-controller/ # ESP32 boot/select controller
│   ├── esp32-uart-bridge/        # UART bridge firmware
│   ├── rp2040-flrc-max/          # RP2040 FLRC tests
│   └── scripts/                  # Build/deploy scripts
├── mesh-stack/                   # ESP-NOW mesh + FLRC bench + LR2021 drivers
├── hardware/                     # PCB design (KiCad), enclosures
├── configs/                      # Range test config presets (JSON)
├── tools/                        # Shared repo-wide tools & scripts
├── docs/                         # Project documentation, ADRs, plans
├── data/                         # Captured test data & analysis
├── tests/                        # Integration tests
├── bom/                          # Bill of materials
├── ansible/                      # Deployment playbooks (range-setup)
├── scripts/                      # Repo-wide automation scripts
└── tracker/                      # Ground station & tracker firmware
```

---

## 6. Key Documentation

| Document | Description |
|----------|-------------|
| **[Harmonized Cross-Board Bench Package](docs/harmonized/HARMONIZED-BENCH-PACKAGE.md)** | Entry point for cross-board (E80 / ESP32 / RP2040) bench work — real repo URLs and branches, build/flash per family, running a session, handing data back |
| [Harmonized Results](docs/harmonized/HARMONIZED-RESULTS.md) | Results summary by board-pair × band × LEN × BR, with raw CSV links; 868 MHz baseline vs 2.4 GHz semantics |
| [Harmonized Run Report Template](docs/harmonized/HARMONIZED-RUN-REPORT-TEMPLATE.md) | Fill-in template for one harmonized run (identity, provenance, matrix, acceptance, results, anomalies) |
| [Bench Console Spec](docs/BENCH-CONSOLE-SPEC.md) | Normative cross-board console protocol (`ID?/SET/N/PKT/STAT?`, framing, bands) |
| **[E80 Range Test Guide](firmware/e80-stm32-bench/docs/RANGE-TEST-GUIDE.md)** | Complete self-contained operator guide — hardware setup, flashing, TX/RX, merge, GPS, troubleshooting |
| [E80 Flashing Guide](firmware/e80-stm32-bench/FLASHING.md) | Detailed flashing procedures (SWD, stm32flash) |
| [Timing Tolerance Analysis](firmware/e80-stm32-bench/docs/timing-tolerance-analysis.md) | T0 sync mechanism analysis |
| [Hardware Integration Findings](firmware/e80-stm32-bench/docs/hardware-integration-findings.md) | Live hardware test results |
| [Operator Quickstart](firmware/e80-stm32-bench/tools/OPERATOR-QUICKSTART.md) | Quick reference for command structure |
| [ADR Index](docs/adr/) | Architecture Decision Records |
| [Hardware Connections](docs/hardware/HARDWARE_CONNECTIONS.md) | Board wiring reference |

---

## 7. Tools Reference

| Tool | Location | Purpose |
|------|----------|---------|
| `e80_bench_ctl.py` | `firmware/e80-stm32-bench/tools/` | Main board controller — TX burst, RX arm, PER measurement, sweep runner |
| `e80_detect.py` | `firmware/e80-stm32-bench/tools/` | Auto-detect E80 board role + serial port (handles CH340 port swapping) |
| `gps_stitch.py` | `firmware/e80-stm32-bench/tools/` | Stitch GPS track points onto RX packet log by nearest timestamp |
| `merge_csvs.py` | `firmware/e80-stm32-bench/tools/` | Merge TX + RX logs into PER report (joins on session/config/pkt_idx) |
| `countdown.py` | `firmware/e80-stm32-bench/tools/` | Countdown to T0 with terminal bell beeps |
| `e80_sweep_full.py` | `firmware/e80-stm32-bench/tools/` | Full modulation sweep (FLRC + LoRa at multiple bitrates/SF) |
| `create-range-test-zip.sh` | `firmware/e80-stm32-bench/tools/` | Build minimal ZIP package for range test operators |

---

## 8. Config Presets

Config files live in `configs/` at the repo root:

| File | Description |
|------|-------------|
| `outdoor-10.json` | Outdoor range test — 10 pkts per config, 868 MHz EU SRD |
| `indoor-baseline.json` | Indoor baseline test |

Each JSON config specifies a list of modulation configurations:

```json
{
  "label": "FLRC-650 LEN64",
  "mod": "flrc",
  "br": 650,
  "pa": 10,
  "freq": 868000000,
  "plen": 64,
  "gap": 5000,
  "n_pkts": 10
}
```

Fields: `mod` (flrc/lora), `sf` (LoRa spreading factor), `bw` (bandwidth kHz),
`br` (bitrate kbps), `pa` (TX power dBm), `freq` (Hz), `plen` (payload bytes),
`gap` (inter-packet gap **µs**), `n_pkts` (packets per config).

---

## 9. Development & Testing

All commands below run from the repository root; none flashes a board or keys a radio.

```bash
# Firmware build (cross-compile with arm-none-eabi-gcc)
make -C firmware/e80-stm32-bench firmware

# Host unit tests (uses system gcc)
make -C firmware/e80-stm32-bench test-host

# Bench pytest suites (they live in the bench tools/ tree, not tests/)
python3 -m pytest firmware/e80-stm32-bench/tools/ -v

# Dry-run of the range test (prints the schedule only, no hardware)
make -C firmware/e80-stm32-bench range-dry-run
```

Two bench tests currently fail on `master` for unrelated reasons
(`test_giftwrap_single_path.py::test_kind_constant_definitions_are_pinned` and a
`cvm_relay_test.py` fixture error); they are not caused by this README change.

### Continuous integration — what actually runs on every push and PR

Three workflows gate the default branch. A red check is a real failure, not decoration.

**`Host Unit Tests`** (`.github/workflows/ci-host-tests.yml`, pinned `ubuntu-24.04`):

| Job | Enforces |
|---|---|
| `host-tests` | Host-side C/C++ suites with no board attached: `nostr_store` (7), relay pipeline (12), tollgate payment proto (133), PAY→ACK harness parser (17), tollgate unit (≈350 across 13 binaries), `ehash-relay` (65), `stratorelay` (11), ESP32↔RP2040 UART telemetry protocol (115), FLRC BT0.5 cross-platform parity (12), v10 connectivity + routing gates |
| `pcb-pipeline` | KiCad-dependent gates: PCB pipeline gate tests, v10 connectivity suite under `pcbnew`, native wing export, **THT solder-access (blocking)**, **regulator pin map vs TI datasheet (blocking)**, **RF handoff regression controls + changed-board gate (blocking)**, **RF port connectivity (blocking)**, wrong-MCU identity refusal, schematic parity |

Several jobs assert that their named cases *actually ran* — a suite that silently
skips is a failure, not a pass. The `pcb-pipeline` job additionally asserts that its
own gate can FAIL, so a vacuous gate cannot masquerade as green.

**`Tests`** (`.github/workflows/test.yml`):

| Job | Enforces |
|---|---|
| `prestretch-readiness` | `scripts/check_prestretch_readiness.py` plus 21 no-skip controls proving the contract refuses commits and releases while the pre-stretch board is incomplete |
| `test` | Regulator/diode staged-commit controls (23 cases), power-budget bookkeeping and staged negative controls, the full pytest suite without native KiCad, THT gate and its self-test, non-blocking pad audit and its self-test |

`test` carries `fetch-depth: 0` and materialises a local `master` ref deliberately:
the provenance tests clone the repo and walk `HEAD~1`, and the gate must be able to
resolve a published tip or it answers CANNOT-DETERMINE rather than passing.

**`Paid transit experiments`** (`.github/workflows/paid-transit.yml`) runs only on
paths under `experiments/paid-transit/**`, enforcing arithmetic, consent and ledger
behaviour with branch coverage.

Run the local equivalents before pushing:

```bash
python3 -m pytest tests/ -v --tb=short          # main suite (no native KiCad)
bash .githooks/pre-commit                        # the same gates as a commit
```

If a check fails after `master` advances mid-run, rebase onto current `master`
rather than assuming a branch defect — a `test` job red solely on the merge ref is
usually this, not your change.

---

## Receive front end — what to buy, what we already own

**Status: receiver not bench-verified. No LNB, injector or SDR model is selected
yet**, and this section is a requirements list plus owned-gear facts, not a
purchase order.

### The owned Red Pitaya is an IF tool, not a receiver

The Red Pitaya on the bench is a **STEMlab 125-14** class board: 2 ch in / 2 ch
out, 14-bit, 125 MS/s, **analog bandwidth DC–60 MHz**, Nyquist **62.5 MHz**. That
makes it genuinely useful and completely unable to see either band we care about:

- **Cannot** verify a passive or divider at 433 MHz (7.2× above its edge) or
  2.4 GHz (40.8× above it). It cannot touch the XR-613's DC–5 GHz range at all.
- **Cannot** transmit FLRC directly: the DACs stop at 60 MHz while the channel
  sits at 2.45 GHz, and FLRC's modem is GMSK plus a proprietary
  FEC/interleaver/packet stack, so reproducing it is a research project, not a
  part substitution.
- **Can** do the jobs it was bought for: IF receiver **behind a downconverter**
  (the 739.5–740 MHz QO-100 IF needs one), IF/waveform generation, spectrum
  monitoring up to 62.5 MHz, an LO source up to 62.5 MHz, and SPI/IRQ logic
  analysis on the radios.

So the QO-100 receive chain does **not** use the Red Pitaya as its receiver. It
uses a USB SDR at 739.5–740 MHz, as the diagram at the top of this README shows.

### USB SDR — requirements, not a model number

Pick a receiver that satisfies all of these, and record the exact model and
firmware before claiming the chain works:

- **Tuning covers 739.5–740 MHz** with margin. A 9.75 GHz LNB LO puts the narrowband
  downlink there; an LNB with a different LO moves it, so verify the LO first.
- **Input is DC-blocked** at the SDR, or a DC block is fitted. The LNB supply is
  injected on the LNB side of the coax; the SDR must never see it. Do not assume a
  dongle's built-in bias tee can power an LNB — typical LNBs draw far more than a
  bias tee supplies, and enabling one into a DC-blocked port does nothing useful.
- **Narrowband performance is adequate**: 2.7 kHz occupied bandwidth signals
  (narrower in some segments), so frequency stability and phase noise matter more
  than instantaneous bandwidth.
- **Sample continuity over USB** is demonstrated, not assumed — record dropouts
  over a declared interval.
- **Gain staging is controllable**, because a strong beacon plus an LNB's ~50 dB
  of gain will overload a cheap front end.

A generic RTL-SDR-class dongle is **not** adequate for 739.5 MHz narrowband work
without a downconverter, and no such converter is specified here. That statement is
a judgement about the parts, not a measurement — no 739.5 MHz capture has been made.

### Bench instruments — measured gap, not a shopping list

- **VNA:** the owned Red Pitaya cannot sweep 433 MHz or 2.4 GHz. The
  [base-station checklist](docs/base-station/BASE-STATION-BOARD-CHECKLIST.md)
  names the **LiteVNA 62 (50 kHz–6.3 GHz, ~€166.99, TO-BUY)** as the instrument
  that covers both bands; a NanoVNA-H4 is cheaper but stops at 1.5 GHz and
  therefore cannot verify a 2.4 GHz port.
- **Divider:** the owned **XR-613 is resistive**, i.e. a fixed ~6 dB split/combine
  bench part with no array gain — not an antenna-array combiner
  ([ADR-080](docs/adr/080-xr613-resistive-divider-bench-tool-not-array-combiner.md)).
- **Mixer:** one unmarked module is owned; its LO/RF/IF ranges and conversion loss
  are **unknown**, so any IF plan that depends on it is unverified.

Nothing here is bought, and no RF measurement at 433 MHz or 2.4 GHz has been made
in this repository. The passives, filter rejection and duplexer isolation remain
**unverified claims** until the instruments exist.

---

## 10. Hardware

| Directory | Description |
|-----------|-------------|
| `hardware/` | Enclosure CAD only (`enclosure/`, `ground-station/dish/`); contains **no** `.kicad_pcb` |
| `tracker/hardware/` | The actual KiCad boards and generators used above |
| `bom/` | Bill of materials |
| `docs/pcb/` | PCB design documentation |
| `docs/hardware-reference/` | Hardware reference materials |

---

## License

See individual source files and `firmware/e80-stm32-bench/third_party/`
for licensing details. Third-party drivers retain their original licenses
(Semtech BSD, ST BSD-3-Clause).

## Historical Cross-Board Bench notes (`range-tests`)

> Archived branch-specific instructions below, **not descriptions of current
> `master`**. Preserve genuine ESP32-C3 and RP2040 bench identities; neither is
> the chosen MCU for new fleet designs. Start with the
> [harmonized package](docs/harmonized/HARMONIZED-BENCH-PACKAGE.md) instead.

Dieser Branch ist die Range-Test-Spur der harmonisierten Cross-Board-Messungen
(E80 STM32+LR2021 / ESP32-C3+LR2021 / RP2040+LR2021). Einstiegspunkt für alles
Weitere ist `docs/harmonized/HARMONIZED-BENCH-PACKAGE.md` im Branch **`main`** desselben
Repos (`https://github.com/felixfelix-bot/balloon-fresh.git`).
> **Wichtig — die Bench-Console liegt NICHT auf diesem Branch.**
> `tools/balloon_sweep.py` und `docs/BENCH-CONSOLE-SPEC.md` gibt es nur auf
> `main` (HARM-Kette, `harm/t5-bench-console`). Auf `range-tests` schlägt
> `ls tools/balloon_sweep.py` fehl. Wer die harmonisierte Console fahren will,
> muss `main` auschecken oder diesen Branch damit mergen; die untenstehenden
> Kommandos sind die *Legacy*-Sweep-Werkzeuge dieses Branches.
### RP2040-Firmware bauen/flashen (dieser Branch)
cd firmware/rp2040
make build-tx        # bzw. build-rx / build-both
make flash-tx        # bzw. flash-rx / flash-both
make monitor-tx      # bzw. monitor-rx
make ports           # Ports neu ermitteln (nicht raten)
### Sweep fahren (Legacy-Weg dieses Branches)
# Board-Mutex ist Pflicht — niemals ohne Lock flashen
BALLOON_TRACK=range-tests python3 ~/repos/balloon-fresh/tools/balloon-board-lock.py \
    acquire board-a --purpose "range sweep" --timeout 120
python3 tools/sweep_flash.py          # flashen
python3 tools/sweep_capture.py 480    # 480 s erfassen (>= 2 Zyklen)
python3 tools/capture_sweep.py        # alternativ: Sweep-Capture
BALLOON_TRACK=range-tests python3 ~/repos/balloon-fresh/tools/balloon-board-lock.py release board-a
Die Ergebnisse und die bekannten Fallstricke dieses Ansatzes (Timing-Drift
zwischen zwei freilaufenden RP2040, Slot-Weiten, IRQ-/RSSI-Opcode-Bugs) stehen in
`docs/bench/SWEEP-RESULTS.md`. Datenübergabe-Konvention dieses Branches:
`docs/data-handover/DATA-HANDOVER-2026-08-17.md`.
### Harmonisierte Session (nur auf `main`)
git checkout main     # Console liegt dort
python3 tools/balloon_sweep.py --tx rp2040 --rx esp32 --session <yymmddHHMM> --dry-run
`REFUSED (pre-hardware, spec enforcement): …` heisst: der Plan verletzt die Spec
(LEN-Cap 255/511, GAP >= 40 000 us bei LEN > 256, Frequenz-Paar). Plan
korrigieren, nicht umgehen. 2.4-GHz-Cross-Board ist nur RP2040<->ESP32 erlaubt.

---

## FIPS over LR2021 / FLRC — reference implementation

A self-contained reference transport lives in
[`reference/fips-lr2021/`](reference/fips-lr2021/README.md).

- native `transports.lr2021` on a pinned FIPS fork (`c03rad0r/fips`, branch
  `balloon-lr2021`), plus a stock-FIPS UDP daemon fallback;
- RP2040 + E80/LR2021 bridge firmware;
- EU 868, US 915 and 2.4 GHz profiles;
- host tests, hardware test scripts and an event runbook.

No PR or issue is opened against `jmcorgan/fips`; the fork tracks upstream and
the event build is pinned by tag `event-2026-11`.
