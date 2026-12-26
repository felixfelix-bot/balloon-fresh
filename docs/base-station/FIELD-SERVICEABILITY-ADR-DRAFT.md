# ADR draft: retained cold-swappable ground-station units

Status: DRAFT — not an accepted numbered ADR or fabrication authorization.
Date: 2026-12-25. Operator direction: implement ground-station radio and S3
serviceability SOON; flight stays solder-down.

## Proposed decision

Use three replaceable daughterboard assemblies (two radios and S3), keyed mating
interfaces and retention independent of contacts. Preserve the existing two-bus
radio roles and USB-first host uplink. Require accessible recovery/programming
and strain-relieved cables. Adopt [interface requirements](FIELD-SERVICEABILITY-INTERFACE.md)
subject to electrical and mechanical review. Connector candidate under review (not
accepted): Harwin Datamate J-Tek 2.00 mm jackscrew pair, see
[connector evidence](../analysis/field-serviceability/CONNECTOR-SELECTION.md).

## Basis and alternatives

The current base-station generator and netlist at `fce0d7d4` describe direct module
sites, not proven swappable assemblies. Solder-down remains simpler but does not
meet the ground service objective. Unretained headers and generic fine-pitch
mezzanines lack proven keying/retention. Whole commercial development boards may
be evaluated but cannot be assumed pin-compatible, USB-safe or mechanically suitable.
Hotplug adds unrequested sequencing/protection complexity and is rejected.

## Consequences and decision boundary

Daughterboards require revised schematic/netlist, carrier, placement/routing and
mechanical artifacts. Added height, mass, contact losses and RF effects remain
unmeasured. Existing ADR-137 no-board-RF policy remains binding; ADR-149/155/166
architecture is retained, and ADR-153's documented proposed status is not promoted
by this draft. No flight decision is superseded. No purchase is authorized.

## Promotion gate

Attach real mating-pair evidence, electrical pin-map review, a cross-family
consultant review and mechanical review before accepting the design. Allocate a
number with `python3 scripts/adr_next_number.py`, move the approved record to
`docs/adr/`, and regenerate its index only at promotion. The present draft does
does not satisfy that acceptance gate. Connector evidence or physical validation that
fails these requirements must reopen the proposed implementation, not weaken the gates.

Documentary connector evidence is now attached (FS1 PARTIAL). It closes part
numbers, drawings, ratings, mating cycles and mated height; it does not close mated
height tolerance, radio-A/B differentiation, pull-out load or USB integrity, and no
part has been mated. Those fields gate placement, not merely procurement.

The USB path for the removable S3 carrier is a distinct FS2/FS4 decision, recorded
OPEN in [USB interconnect decision](../analysis/field-serviceability/USB-INTERCONNECT-DECISION.md):
the S3 is Full-Speed-only (12 Mbps), and Harwin HT019 characterises the Datamate
family only from 50 MHz up and on the L-Tek part, so it neither qualifies nor
disqualifies the Full-Speed link. Recommended fail-closed default is a dedicated
USB-C/service connector pending bench; not accepted here.

## For future sessions

Use the current [ground-station roadmap](../roadmap-ground-station.md), not the
historical flight PCB roadmap. Inspect the v2 base-station generator/netlist;
complete gates FS1–FS7 before claiming serviceable hardware.
