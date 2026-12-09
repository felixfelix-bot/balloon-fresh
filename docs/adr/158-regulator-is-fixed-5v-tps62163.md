# ADR-158 — The regulator is the fixed 5 V TPS62163; the divider on the board is a defect

- **Status:** accepted (datasheet-derived; no operator input needed)
- **Date:** 2026-12-02
- **Resolves:** the regulator contradiction that blocked ADR-155 step 2 and every downstream layout step
- **Relates:** ADR-149, ADR-155 §Order of work, `docs/analysis/base-station-adr149/ELECTRICAL-GAP.md`

---

## 1. The contradiction, stated exactly

Two artefacts disagreed and neither was derivable from the other:

```
gen_base_station_netlist.py    U_REG = TPS62163DSGR   "fixed 5V buck (3-17V in, 1A out)"
                               comment: "Fixed TPS62163: FB -> AGND. EN -> VIN per TI typical application."

base_station_routed_final      U_REG = TPS62162        "5V buck"
                               R_FB1 = 100k  (+5V_PCBA -> REG_FB)
                               R_FB2 = 22.6k (REG_FB    -> GND)
```

Measured on the board: `U_REG` pad 4 `REG_FB` carries the divider midpoint; pad 5 `+5V_PCBA`
feeds `U_LDO` (3.3 V LDO for the MCU) and `TP_5V`. **The rail is genuinely 5 V.**

## 2. What the datasheet settles (TI SLVSAM2 Rev. E §5, §9.2.2.2)

| part | output |
|---|---|
| TPS62160 | **adjustable** 0.9–6 V, via divider, FB regulated to **800 mV** |
| TPS62161 | fixed (1.8 V class) |
| **TPS62162** | **fixed 3.3 V** |
| **TPS62163** | **fixed 5.0 V** |

For fixed versions: *"the FB pin is pulled down internally and may be left floating. It is
recommended to connect it to AGND to improve thermal resistance."*

## 3. Decision

**The regulator is the fixed 5 V TPS62163** (`TPS62163DSGR`, WSON-8). `REG_FB` connects to
**GND**, not to a divider. `R_FB1` and `R_FB2` are **not fitted**.

This matches the generator, matches the 5 V rail the rest of the board consumes, and matches TI's
own recommended application.

## 4. The board's version is wrong in three independent ways

1. **Wrong part.** TPS62162 is **3.3 V fixed**, so `U_REG` would regulate to 3.3 V, and `U_LDO`
   (a 3.3 V LDO) would then have almost no headroom — the MCU rail would sag or drop out. The
   board silkscreen says "5V buck" while carrying a 3.3 V part.
2. **Divider on a fixed part.** A divider from `+5V_PCBA` to `REG_FB` to GND on a *fixed* device
   does nothing useful: the FB pin is internally pulled down and ignored. It draws 41 µA
   continuously for no function.
3. **If the part were the adjustable TPS62160**, the divider 100k / 22.6k would give
   `0.8 × (1 + 100/22.6) = 4.34 V`, not 5 V. So the divider is also wrong for the part it
   superficially looks designed for. Whichever of the two readings you take, this network is not
   a 5 V setting.

## 5. What must change, and what it costs

**Board:** `U_REG` → `TPS62163DSGR`; `REG_FB` → GND; delete `R_FB1`, `R_FB2`. Three footprint
changes, no area cost (two 0402s are freed).

**Generator:** already correct. Its comment "FB -> AGND" is right; no change.

**BOM:** one line changes from TPS62162 to TPS62163. Both are the same WSON-8 package and the same
price class, so this is not a cost decision.

**Nothing is fabricated, so this costs nothing but the edit.** Recorded here because the next
person to open ELECTRICAL-GAP.md would otherwise still see it listed as blocked on the operator.

## 6. Why this did not need the operator

The question was previously put to the operator as "which do you want: fixed TPS62163 or
adjustable TPS62162 + divider?" That was the wrong question: it presented a datasheet fact as a
preference. The rail is 5 V, the generator already says fixed 5 V, and TI's part numbering says
only TPS62163 delivers that. There was no design choice to make — only a defect to name.

## 7. For future sessions

**Rule:** the base station regulator is `TPS62163`, fixed 5 V, `REG_FB` to GND, no divider.

```bash
grep -n "TPS6216" tracker/hardware/base_station/gen_base_station_netlist.py   # expect TPS62163
python3 -c "import pcbnew;b=pcbnew.LoadBoard('docs/analysis/base-station-adr149/base_station_routed_final.kicad_pcb');print([str(f.GetValue()) for f in b.GetFootprints() if str(f.GetReference())=='U_REG'])"
```
