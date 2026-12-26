# Ground-station field-service interface specification

Status: DRAFT requirements, 2026-12-25. Operator approved SOON implementation;
this milestone specifies interfaces, not manufactured or qualified hardware.
Flight hardware remains solder-down and is out of scope.

## Baseline and authority

Inspected baseline `fce0d7d421ac50a13b046c642a805562505a89c5`:
`tracker/hardware/base_station/gen_base_station_netlist_v2.py` and
`tracker/hardware/base_station/base_station_v2.net`. ADR-149 scopes the control
board, ADR-153 proposes the two-radio duplex split, ADR-155 selects the S3,
and ADR-166 selects USB CDC-NCM first. Preserve those interfaces; this proposal
adds a service boundary, not a radio or host-uplink architecture replacement.
The current generator is not evidence that a swappable carrier exists.

## Proposed replaceable units

Three independently replaceable daughterboards: RX radio, TX radio and S3
controller. Solder each module to its daughterboard; mate daughterboards to the
base-station carrier. Do not treat bare castellated modules as plug-in parts.
All swaps are **cold-swap only**: stop transmit, disconnect external power AND
USB/backfeed sources, verify discharge, apply ESD precautions, then release
retention. No hotplug or live insertion is supported.

| Boundary | Required logical nets (not a connector pin allocation) |
|---|---|
| Radio 1 | +3V3_LR, GND returns, SPI1_MISO/MOSI/SCK, LR1_CS_N/IRQ/BUSY/RESET_N |
| Radio 2 | +3V3_LR, GND returns, SPI2_MISO/MOSI/SCK, LR2_CS_N/IRQ/BUSY/RESET_N |
| S3 | +3V3_MCU, GND returns, both radio buses/control groups above, MCU_EN, USB_DP/DN, REG_PG, PPS_IN, I2C_SCL/SDA |
| Service | Accessible programming/recovery: verified UART TX/RX, boot strap, EN and GND; power reference and backfeed policy explicitly documented |

These are source-derived net names, not a verified GPIO/pad oracle. Reconcile
module datasheets, schematic and netlist before assigning connector contacts.
In particular the generator's J_SWD comment promises TX/RX/EN/GND but its
emitted pins are supply/TX/GND/RX; MCU_TX/RX are not connected in its U_MCU
mapping. This must be resolved, not copied into a claimed working service port.
Reconcile USB connector, protection, boot strapping and all service-net endpoints.

## Mandatory constraints before connector freeze

- Exact manufacturer mating pair and orderable suffixes, both drawings and
  datasheet revisions, pin-one orientation, polarization and mis-mate proof.
  Prevent reversed, offset and wrong-slot installation mechanically, not by color.
- Captive screws/standoffs or positive mechanical latches carry withdrawal,
  vibration and cable loads independently of electrical contact friction.
  Fine-pitch mezzanines are not automatically retained.
- Multiple GND returns placed with power and fast signals; allocate contacts
  only after DC/peak current, simultaneous-load derating, contact resistance,
  allowable voltage drop, temperature rise and mating-cycle requirements are set.
  Keep local decoupling at the loads; specify which board owns each capacitor,
  pull-up and reset circuit. A separate radio LDO alone proves no fault isolation.
- Power-off/high-impedance defaults, CS/reset behavior, absent-unit behavior and
  no backfeed through USB or GPIO must be reviewed and measured.
- USB differential impedance, connector discontinuities, return continuity,
  routing length/skew and ESD topology require a stackup-specific review and
  actual enumeration/traffic testing; no arbitrary header is presumed USB-safe.
- No RF copper or RF connector on the carrier or our daughterboard laminate:
  antenna feed attaches at the module per ADR-137. Verify the actual module
  variant supports the intended attachment. Provide coax strain relief and
  access without loading module sockets; respect vendor bend/mating limits.
- Module-native coax does **not** eliminate RF revalidation: changed ground,
  geometry, cable dress and shielding can alter desense, emissions and link margin.
- Reserve tool access to retention, programming, reset/boot and cable release
  inside the enclosure. Stack height and mass remain unspecified until real
  mating parts, daughterboards and retention hardware are selected and measured.
- Count unique logical module terminals by pad number, not physical pad primitives;
  exposed-pad subdivisions are not extra connector signals. F33 J_VCC is a
  **flight** concern, not a base-station interface requirement.

## S3 replacement and acceptance

Record station identity separately from replaceable MCU MAC/USB identity. Define
an authenticated backup/restore procedure for configuration, provisioning and
calibration, firmware version compatibility, and host device rebinding. Do not
blindly clone device-bound secrets or eFuse state. Missing/incompatible restored
configuration must inhibit TX until validated. Verify recovery from a blank spare
and rejection of a wrong-role module before declaring a field swap successful.

## Open evidence register

Selection: **PARTIAL — placement and routing still prohibited.** A documented
candidate pair now exists: Harwin Datamate J-Tek `M80-5101642` (carrier male,
internal-thread jackscrews) mating `M80-4001642` (daughterboard female, captive hex
jackscrews); radio 2 uses the 10+10 `M80-5102042`/`M80-4002042` and S3 the 17+17
`M80-5103442`/`M80-4003442`, so position count makes a wrong-slot insertion
mechanically impossible. Evidenced: order codes, `C005` issue 31 and `DRG-00796`/
`DRG-01235` drawings, 7.30 mm mated height (profile table), 500 mating cycles,
3.3 A single / 3.0 A all-contacts-loaded per contact at 25 °C derating to 2.6 A/2.2 A
at 85 °C, 20–25 mΩ, −55…+125 °C, and vibration/shock severities explicitly stated as
valid only with jackscrews or latches engaged.

Still OPEN, and blocking: mated-height **tolerance** and the 3-D stack; physical
radio-A-vs-radio-B non-interchangeability (this family offers no coding keys, so
differing position count is the only proof); mated pull-out/cable-pull retention load;
USB differential-integrity evidence through this pair; local temperature rise; price,
MOQ and lead time. Full evidence and rejected alternatives:
[connector selection](../analysis/field-serviceability/CONNECTOR-SELECTION.md).
The USB interconnect itself is a separate, still-OPEN FS2/FS4 decision: the S3 is
Full-Speed-only (12 Mbps), Harwin HT019 characterises the family only from 50 MHz up
and on the L-Tek part, so it neither qualifies nor disqualifies the Full-Speed link.
See [USB interconnect decision](../analysis/field-serviceability/USB-INTERCONNECT-DECISION.md).
Vendor figures are not bench results — nothing here was mated or measured.

Bench source-isolation testing must exercise USB, external power and relevant
powered interfaces individually and in permitted combinations, measuring unintended
rail energization. Fully disconnected discharge checks alone do not prove absence
of back-power. Compare baseline and swapped-module packet performance and inspect
antenna/cable integrity; define limits before testing.

No mating connector has been physically mated or measured; the selection above is
documentary evidence only, from manufacturer pages and component specifications. Before
commitment, attach manufacturer evidence for both halves, retention hardware,
ratings, mating endurance, dimensional stack and availability; a pitch/family
name or footprint alone is insufficient. Assign numeric acceptance limits for
current/thermal margin, USB/SPI performance, retention load, swap cycles and RF
regression before executing tests. Schematic changes and generator/netlist changes
are expected; their scope remains pending electrical review.

See [roadmap](../roadmap-ground-station.md) for ordered completion gates and
[ADR draft](FIELD-SERVICEABILITY-ADR-DRAFT.md) for the proposed decision.
