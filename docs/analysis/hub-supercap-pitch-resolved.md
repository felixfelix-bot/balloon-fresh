# Land pitch resolved: 3.20 mm, by the manufacturer's mechanical table

**Status:** conflict resolution. Supersedes the pitch in `hub-supercap-land-fix.md` (my
PR #596). One value wins; the other is wrong.
**Date:** 2026-11-28

---

## 0. The conflict

Master carried two supercap land patterns for the same part:

| Artifact | Pitch | Where |
|---|---|---|
| `CP_Radial_D8.0mm_P3.50mm` | **3.50** | `custom.pretty/` (my PR #596) |
| `CP_Radial_D8.0mm_P3.20mm_SCC` | **3.20** | `footprints/scc/` (parallel session) |

**3.20 wins. My 3.50 was wrong**, and the way it was wrong is worth recording because
I stated the opposite with confidence.

## 1. Why I got it wrong

My #596 said:

> "KiCad has no Ø8/P3.2 land … P3.50 is the nearest canonical part … The 0.3 mm is
> taken up by lead bend."

That reasoning is built on a **library** constraint, not a **part** constraint. It
answers "what is the closest thing KiCad ships" when the question was "what does the
manufacturer specify". I then dressed the substitution up as a physical explanation
(lead splay), which made an unverified choice read like an engineering judgement.

**The root error: I queried a footprint library and treated its limitations as the
part's specification.**

## 2. The evidence that settles it

Two different AVX SCC datasheet copies were in play, and **they disagree**:

| Source | Revision | D=8 → P | D=10 → P |
|---|---|---|---|
| `farnell.com/datasheets/2194051.pdf` (my copy) | **no revision string** | **3.5** | **5.5** |
| `datasheets.kyocera-avx.com/AVX-SCC.pdf` | **TDS-SC-0001 Rev 11** | **3.2** | **5.0** |

```
$ curl -sL https://datasheets.kyocera-avx.com/AVX-SCC.pdf -o scc.pdf
$ pdftotext -q -layout scc.pdf - | grep -E "^ *(6\.3|8|10|12\.5) +[0-9.]+ +0\.[0-9]"
        6.3      2.3      0.6
        8        3.2      0.6      <- SCCR20B335SRB is D=8
        10       5.0      0.6
        12.5     5.5      0.6*
```

**The current manufacturer revision, from the manufacturer's own domain, says 3.2.**
My Farnell copy carries **no revision identifier at all** — it is an older or
distributor-rehosted revision, and I used it without checking which revision I had.

This is the second time tonight a **secondary source beat the primary in my own
work**, and the first was also me. The lesson is not "trust distributors less"; it is
**record the datasheet revision alongside the number**. A pitch with no revision
attached is not evidence.

## 3. The correct footprint

`tracker/hardware/footprints/scc/CP_Radial_D8.0mm_P3.20mm_SCC.kicad_mod`, verified
by loading it (not by reading the name):

```
pads 2, pitch 3.200 mm, pad 1.60 mm, drill 0.70 mm
```

**Drill 0.70, not KiCad's 0.80.** A 0.8 mm hole in a 0.6 mm lead is a sloppy joint on
the part that carries the transmit burst; 0.70 is the correct clearance for a 0.6 mm
lead and the parallel analysis reached the same value independently.

## 4. The board, rebuilt on the 3.20 land and re-verified

`docs/analysis/chip-level-42x38-landfix/hub_chip_level_42x38_landfixed.kicad_pcb`
SHA256 `23e605ed094b03604b7dbcbcbdb83a9f47397dd24b70715b556860232b76ef28`

| Check | Result |
|---|---|
| supercap footprint | **`CP_Radial_D8.0mm_P3.20mm_SCC`** |
| pitch (measured from the file) | **3.20 mm** |
| drill | **0.70 mm** |
| caps on | **BACK**, same position/rotation as before |
| overlapping pairs, front | **0 / 5 parts** |
| overlapping pairs, back | **0 / 4 parts** |
| DRC `courtyards_overlap` | **0** |
| DRC `silk_overlap` | **0** |
| DRC `unconnected_items` | 0 (nothing routed by design — ADR-120 R3) |
| DRC `lib_footprint_issues` | 9 — see §6 |
| outline | 42.15 × 38.09 mm bbox = 16.05 cm² (nominal 42.0 × 37.94) |

**Area consequence: none.** The D8/P3.20 courtyard is within 0.001 cm² of D8/P3.50 —
0.3 mm of pitch sits inside an 8 mm body circle. The pitch fix is free in area and
decisive for assembly.

## 5. What this does NOT fix

- **Still 9 of 49 footprints.** No passives: no decoupling, no ADR-006 balancing
  resistors, no BAT54, no TPS7A02, no `J_PROG`/`J_HUB_PV`/`J_VCC`/`J_W1–W4`.
- **Still unrouted** by design.
- **Still not order-ready.**

## 6. The 9 `lib_footprint_issues` need individual review

This is the third land-pattern defect found on this board, and `lib_footprint_issues`
is exactly the category where a land error hides. It must be read item by item on the
next pass, not dismissed as cosmetic.

## 7. Reproduction

```
curl -sL https://datasheets.kyocera-avx.com/AVX-SCC.pdf -o /tmp/scc.pdf
pdftotext -q -layout /tmp/scc.pdf - | grep -E "^ *8 +[0-9.]+ +0\.[0-9]"   # -> 8 3.2 0.6

git show origin/master:tracker/hardware/footprints/scc/CP_Radial_D8.0mm_P3.20mm_SCC.kicad_mod \
  > /tmp/sccfb/CP_Radial_D8.0mm_P3.20mm_SCC.kicad_mod
NEW_FP=CP_Radial_D8.0mm_P3.20mm_SCC /usr/bin/python3 docs/analysis/hub-supercap-land-swap.py \
  placed.kicad_pcb out.kicad_pcb /tmp/sccfb C_CAP1,C_CAP2
kicad-cli pcb drc --severity-all --output drc.rpt out.kicad_pcb
```

## 8. Correction record

| Claim | Where | Status |
|---|---|---|
| "P3.50 is the nearest canonical part, 0.3 mm taken up by lead bend" | my #596 | **WRONG** — a library limit presented as a part spec |
| "drill 0.80" | my #596 | **wrong** — 0.70 is correct for a 0.6 mm lead |
| "nominal pitch 3.2" | my #596 | **right, and I overrode it** |
| "D8 → P3.5" | Farnell copy, no revision | **superseded** — Rev 11 says 3.2 |
| "D8/P3.20, drill 0.70" | parallel session | **confirmed correct** |
| "3.50 vs 3.20 is a 0.001 cm² area difference" | parallel session | **confirmed** |
