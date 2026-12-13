# Site C expander investigation — NOT IMPLEMENTED

Status: research candidate, not qualified hardware. No pin assignment or board change is authorized by this note alone.

## Primary pin-table evidence

Microchip DS20001952 (search extraction identifies revision E), Table 2-1:
https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP23017-MCP23S17-16-Bit-IO-Expander-with-Serial-Interface-DS20001952.pdf

SSOP/SOIC/SPDIP mapping: GPA0=21, GPA1=22, GPA2=23, GPA3=24; these are bidirectional. GPA7=28 and GPB7=8 are output-only on MCP23017. Do not assign BUSY/IRQ to either pin 7. A0/A1/A2=15/16/17 and RESET=18 require external bias. VDD=9, VSS=10, clock=12, SDA=13. Verify against the downloaded primary PDF and selected package before implementation; this pass used the indexed primary-source text.

A candidate using GPA0/GPA1 for CS/RESET and GPA2/GPA3 for BUSY/IRQ fits those direction capabilities. This is NOT a completed circuit or firmware contract. Power-on outputs, external bias, output-latch initialization before direction changes, supply-off behavior and reset sequencing remain to qualify.

## Current bus evidence

`tracker/hardware/connectivity/v11_pinmap.reg` declares ADS1115 addresses 0x48 and 0x49, and shared I2C SDA/SCL to U6. The emitted `v11_flight.net` identifies U6 as MS5611-01BA. Its exact address selection and every bus member must still be checked against the primary device documents before accepting an MCP23017 address. No collision-free verdict is claimed here.

## Remaining functional checks

BUSY reads must gate SPI transactions, not merely be periodically sampled without a handshake. IRQ service requires a verified latched-status/polling strategy or a qualified interrupt path. Establish maximum service latency from radio mode/firmware requirements and bus contention; nominal I2C speed alone proves neither. Do not join push-pull outputs or consume reserved boot/cut-control GPIOs to hide the shortage.

Existing design proposal: `docs/fab/V11-DESIGN-SPEC.md` §4 names MCP23017-E/SS. Its statement about two spare MCU pins predates v11 cut-control reservations and is not current availability evidence.
