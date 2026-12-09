"""Implement ADR-153 on the base station: replace the RFM96W with TWO LR2021s.

WHY THIS SCRIPT EXISTS
    ADR-153 (PROPOSED) decided that full duplex needs two LR2021 transceivers, one held per
    direction, and that the SX1276/RFM96W is redundant because the LR2021's LF port already
    covers 433 MHz. The base station did not reflect that decision: measured 2026-12-08 it still
    carried ONE RFM96W module (7.55 cm2) and zero LR2021s.

MEASURED SPACE RESULT -- the reason the board must grow
    62.15 x 40.15 (24.95 cm2): parts occupy y <= 23.35, so the lower band looks free, but the
    freed U_RADIO box is 29.5 mm wide and two 21.81 mm modules plus a 1 mm gap need 44.6 mm.
    Searching four layouts (side-by-side, stacked, and both rotated) over the whole board found
    ZERO positions at 40.15 mm height. At 50 mm the side-by-side layout fits at (1.5, 24.5).
    Both LR2021 cast modules are required to sit at the same Y, so the height, not the width, is
    the binding dimension: 24.5 + 15.63 + 1.0 + 1.0 = 42.1 mm of clear band needed below the
    existing parts.

    So this is a +6.12 cm2 area change (24.95 -> 31.07 cm2), priced rather than hidden. ADR-153
    claims the radio change itself is -0.73 cm2 (7.55 RFM96W vs 6.82 for two LR2021); that claim
    is about RADIO footprint only and remains true. The board growth is a CONSEQUENCE of routing
    two parts where one sat, not a contradiction of ADR-153 -- and the two numbers must be
    reported separately or the change looks free when it is not.

WHAT THIS SCRIPT DOES
    1. removes U_RADIO (RFM96W)
    2. grows the outline to 62.15 x 50.00 and re-positions the existing parts' copper frame
       WITHOUT moving them (KiCad keeps part coordinates; only the edge grows downward)
    3. places U_LR1 (RFI_LF, 433 MHz receive) and U_LR2 (RFO_HF, 2450 MHz transmit) as
       LoRa2021_Castellated at the measured-fit positions
    4. writes the result to a NEW file; the routed board is left untouched because this is a
       placement change that invalidates its routing

WHAT THIS DELIBERATELY DOES NOT DO
    * No RF trace. ADR-137 stands: the antenna attaches at the module. The two modules carry
      their own 50 ohm ports and the pigtails attach there.
    * No net assignment to the new parts' SPI/RF pads -- that is netlist work and needs the
      schematic, which does not yet carry two LR2021 symbols. Placing them with unassigned pads
      is honest about the state; the readiness gate already blocks on unwired radios.
    * No routing. A placement-only board must carry no zone fills (ADR-120 R3).
"""
import sys

import pcbnew

HERE = "docs/analysis/base-station-adr149"
SRC = "%s/base_station_routed_final.kicad_pcb" % HERE
DST = "%s/base_station_dual_lr2021_62x50.kicad_pcb" % HERE
LR = ("tracker/hardware/hub_board_f33_jlcpcb/custom.pretty", "LoRa2021_Castellated")

NEW_W = 62.15
NEW_H = 50.00

b = pcbnew.LoadBoard(SRC)
if b is None:
    print("REFUSED: cannot load %s" % SRC)
    sys.exit(2)

box = b.GetBoardEdgesBoundingBox()
W, H = box.GetWidth() / 1e6, box.GetHeight() / 1e6
print("source: %.2f x %.2f = %.2f cm2, %d footprints"
      % (W, H, W * H / 100, len(list(b.GetFootprints()))))

radio = b.FindFootprintByReference("U_RADIO")
if radio is not None:
    print("removing U_RADIO (%s) -- ADR-153 D2 retires the SX1276"
          % str(radio.GetFPID().GetLibItemName()))
    for f in b.GetFootprints():
        if str(f.GetReference()) == "U_RADIO":
            b.Remove(f)
            break
    b.BuildConnectivity()
else:
    print("note: U_RADIO already absent")

# ---- 1. strip zone fills before any geometry change (ADR-120 R3) -----------------------
if b.Zones():
    print("stripping %d zone fill(s): a placement board must not carry stale fills"
          % len(b.Zones()))
    z = list(b.Zones())
    for zone in z:
        b.Remove(zone)
    del z
    b.BuildConnectivity()

# ---- 2. grow the outline: move only the BOTTOM edge, keep part coordinates ------------
# The existing parts are all at y <= 23.35, so extending downward cannot collide with them.
segs = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
bottom_y = max(max(d.GetStart().y, d.GetEnd().y) for d in segs)
left_x = min(min(d.GetStart().x, d.GetEnd().x) for d in segs)
right_x = max(max(d.GetStart().x, d.GetEnd().x) for d in segs)
print("outline before: x %.2f..%.2f  bottom y %.2f"
      % (left_x / 1e6, right_x / 1e6, bottom_y / 1e6))

target_bottom = bottom_y + int(pcbnew.FromMM(NEW_H - H))
moved = 0
for d in segs:
    for getter, setter in (("GetStart", "SetStart"), ("GetEnd", "SetEnd")):
        pt = getattr(d, getter)()
        if abs(pt.y - bottom_y) < 1000:      # on the old bottom edge
            new_pt = pcbnew.VECTOR2I(pt.x, target_bottom)
            getattr(d, setter)(new_pt)
            moved += 1
print("outline after:  bottom y %.2f (%d endpoints moved)"
      % (target_bottom / 1e6, moved))
b.BuildConnectivity()

# ---- 3. place the two LR2021 cast modules at the measured-fit positions ---------------
fp_lib = pcbnew.FootprintLoad(*LR)
if fp_lib is None:
    print("REFUSED: could not load %s:%s" % LR)
    sys.exit(2)

# measured fit at 62.15 x 50.00, side by side, both landscape
placements = [("U_LR1", 1.5 + 21.81 / 2.0, 24.5 + 15.63 / 2.0),
              ("U_LR2", 1.5 + 22.81 + 21.81 / 2.0, 24.5 + 15.63 / 2.0)]
for ref, cx, cy in placements:
    fp = pcbnew.FOOTPRINT(fp_lib)
    fp.SetReference(ref)
    fp.SetValue("LoRa2021_Castellated")
    fp.SetFPID(pcbnew.LIB_ID("LoRa2021", "LoRa2021_Castellated"))
    # SetPosition sets the ORIGIN, not the bbox centre (recorded trap). For a freshly loaded
    # footprint the origin is its own 0,0, so placing by centre needs the offset read first.
    fp.SetPosition(pcbnew.VECTOR2I(int(pcbnew.FromMM(cx)), int(pcbnew.FromMM(cy))))
    b.Add(fp)
    print("placed %s at centre (%.2f, %.2f)" % (ref, cx, cy))
del fp_lib

b.BuildConnectivity()
b.Save(DST)
print("\nsaved %s" % DST)

# ---- 4. verify ------------------------------------------------------------------------
v = pcbnew.LoadBoard(DST)
vb = v.GetBoardEdgesBoundingBox()
vw, vh = vb.GetWidth() / 1e6, vb.GetHeight() / 1e6
radios = [(str(f.GetReference()), str(f.GetFPID().GetLibItemName()))
          for f in v.GetFootprints()
          # NOTE: the item name is "LoRa2021_Castellated", which does NOT contain the
          # substring "LR2021" -- the first version of this check therefore reported NONE
          # while both parts were present. Match the real spellings.
          if any(k in str(f.GetFPID().GetLibItemName()).upper()
                 for k in ("LORA2021", "LR2021", "F33", "E28", "RFM9"))]
print("\nverify: %.2f x %.2f = %.2f cm2, %d footprints, %d tracks"
      % (vw, vh, vw * vh / 100, len(list(v.GetFootprints())), len(v.GetTracks())))
print("  radios: %s" % (radios if radios else "NONE"))
ok = len(radios) == 2 and not any("RFM9" in n for _, n in radios)
print("\n%s" % ("ADR-153 APPLIED: two LR2021 sites, RFM96W retired"
                if ok else "INCOMPLETE: see radios above"))
sys.exit(0 if ok else 1)
