# FINDING: the barometer (U6) is strapped into SPI mode, but wired as I2C

**Measured 2026-12-13 on `hub_board_v10.kicad_pcb`, `hub_board_v9.kicad_pcb` and
`hub_board_v11_stage1.kicad_pcb` with the KiCad 9.0.9 bindings. U6 is FITTED on all three.**

## The measurement

`U6` = `LGA-8_3x5mm_P1.25mm`, value `MS5611-01BA`. Pad nets are identical on every board:

```
pad 1 VDD   -> +3V3
pad 2 PS    -> GND        <-- selects SPI
pad 3 GND   -> GND
pad 4 CSB   -> +3V3
pad 5 CSB   -> +3V3
pad 6 SDO   -> GND
pad 7 SDA   -> /I2C_SDA
pad 8 SCLK  -> /I2C_SCL
```

`IsDNP() == False`, `IsExcludedFromBOM() == False` on v10.

## What the datasheet requires

TE/MEAS MS5611-01BA03, "Digital Inputs" and "I2C MODE" sections
(`ENG_DS_MS5611-01BA03_B3.pdf`):

> Pulling the Protocol Select pin PS to low selects the SPI protocol, pulling PS to high
> activates the I2C bus protocol.

> In I2C-Mode the complement of the pin CSB (Chip Select) represents the LSB of the I2C
> address. … The pin CSB shall be connected to VDD or GND (do not leave unconnected!).

The address is `111011Cx`, where **C is the complement of the CSB pin**.

## The conflict

The board drives `PS` to **GND**, which the datasheet defines as **SPI mode**. So the part
powers up expecting SPI: `SDO` is then a *serial data output*, and `SCLK`/`SDI` are the clock
and data-in. The board instead connects `SDA` to `/I2C_SDA` and `SCLK` to `/I2C_SCL` and
expects I2C.

The I2C address is also mis-derived in the project's own records. `v11_analog_channels.json`
declares `"0x76"/"0x77"` with the basis `"SDO/CSB pin strap"`, and
`test_v11_scap_adc.py` G5 prints `U6 MS5611-01BA=0x77`. Per the datasheet the LSB comes from
**CSB alone**, and CSB is tied **+3V3**, so the complement is 0 and the address would be
**0x76**, not 0x77. (Both are clear of 0x48/0x49, so the G5 collision verdict is unaffected;
the address value itself is wrong.)

## What this does and does not prove

- **Proved:** the pin straps on the board contradict the interface the board is wired for and
  contradict the address the project's own gate asserts. These are static, checkable facts.
- **Not proved:** that the part is *silent* on the bus. The MS5611 is 3.3 V and the strap is a
  static level, so the honest statement is that the wiring does not implement the documented
  I2C configuration — not that a specific failure was observed on hardware. No bench
  measurement was taken.

## Consequence

`U6` is the barometer behind the altitude/pressure chain. If it does not answer on
`/I2C_SDA` at the documented address, the v10 boards already ordered cannot read pressure.
That matters beyond this board: the pre-stretch/pressure controller derives from the same
sensing core, so the strap is inherited wherever that symbol is reused.

## Fix, in order of preference

1. **Strap `PS` (pad 2) to `+3V3`** and leave CSB at `+3V3`. That is the datasheet's I2C
   configuration and yields address **0x76**. This is a one-net change per board.
2. If SPI was actually intended, drive `PS` low deliberately, wire `SCLK`/`SDI`/`SDO`/`CSB`
   as SPI, and drop the I2C claim and the address entry.

Do not "fix" this by editing the gate's address constant: the gate would then agree with the
board and both would remain wrong.

## Reproduce

```bash
/usr/bin/python3 - <<'PY'
import pcbnew
for path in ('tracker/hardware/hub_board_v9.kicad_pcb',
             'tracker/hardware/hub_board_v10.kicad_pcb',
             'tracker/hardware/hub_board_v11_stage1.kicad_pcb'):
    b = pcbnew.LoadBoard(path); f = b.FindFootprintByReference('U6')
    n = {p.GetNumber(): p.GetNetname() for p in f.Pads()}
    print(path, 'PS(pad2)=', n.get('2'), 'CSB(pad4)=', n.get('4'))
PY
```
