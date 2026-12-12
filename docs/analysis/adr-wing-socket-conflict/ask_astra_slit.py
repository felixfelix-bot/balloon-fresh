#!/usr/bin/python3
"""Ask Astra (tier/visual-consultant) about the J_W1 slit.

Read-only consultant. Sends the rendered figure plus the measured geometry and
asks for a spatial verdict. Records the SERVED model id, because an alias is not
a model (AGENTS.md, standing authority section).
"""
import base64
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
PNG = HERE / "notch-geometry.png"
URL = "http://127.0.0.1:9099/v1/chat/completions"

b64 = base64.b64encode(PNG.read_bytes()).decode()

QUESTION = """You are reviewing one board detail on a KiCad hub PCB. Answer as a read-only
spatial reviewer; you cannot edit files. Be concrete and state uncertainty plainly.

THE MEASUREMENT (read from the board file, not estimated):
- Connector J_W1 origin (0, 40) on a board whose outline is a 72 x 80 mm rectangle, 1.6 mm thick.
- Inside J_W1's footprint: FOUR Edge.Cuts segments forming a CLOSED 6.000 mm (x) by 0.500 mm (y)
  rectangle. Its x=0 side is exactly coincident with the board's left outline edge. So it is a
  0.500 mm wide slit, 6.000 mm deep, cut in from the board edge.
- Four SMD lands at x=3.000 mm, each 4.0 x 1.2 mm, at y = -2.7, -0.9, +0.9, +2.7. Each land
  exists on BOTH F.Cu and B.Cu at the same position (no via, no barrel).
- Land nets: pad1 /W1_SOLAR_P, pad2 GND, pad3 /CUT_SENSE_W1, pad4 /W1_SOLAR_N.
- The slit's long edges (y = +/-0.250) are 0.050 mm from the inner long edge of pad 2 and pad 3.
- A 1.0 mm keep-out is drawn as a dashed Dwgs.User rectangle x -1.0..7.0, y -1.45..1.45.

THE QUESTION:
1. What is this 0.5 mm slit most likely FOR, given it separates a GND land from a CUT_SENSE land by
   0.05 mm of routed air on both copper faces? Name the plausible purposes in order of likelihood,
   and say what evidence would distinguish them.
2. Is a 0.5 mm-wide, 6 mm-deep edge slit a fabrication feature JLCPCB will actually route, or is it
   below a practical minimum for an edge cut? Cite the practical limit if you know it, and mark it
   as recollection vs. sourced if you are not certain.
3. Does the 0.05 mm clearance from pad 2 and pad 3 create a manufacturing risk (slit breakout /
   copper exposure / solder wicking into the cut), or is it a normal isolation gap?
4. Two candidate designs exist for the wing interface: (A) a 0.9 mm milled slot the wing tab slides
   into, (B) plain flush pads butted to the wing. This board is NEITHER - it has the slit plus
   lands that flank it. Which option should the slit belong to, and does the slit survive that
   choice? Answer as a recommendation with the reason, and name what would change your answer.

Keep it under 450 words. Do not restate the measurement back to me; go straight to the judgements."""

payload = {
    "model": "tier/visual-consultant",
    "messages": [{
        "role": "user",
        "content": [
            {"type": "text", "text": QUESTION},
            {"type": "image_url",
             "image_url": {"url": "data:image/png;base64," + b64}},
        ],
    }],
    "max_tokens": 1400,
}

req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
                             headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=300) as r:
        raw = r.read().decode()
        served = r.headers.get("X-Served-Model") or r.headers.get("X-Model")
except Exception as e:  # noqa: BLE001
    print("REQUEST FAILED:", type(e).__name__, e)
    sys.exit(1)

d = json.loads(raw)
print("served model field:", d.get("model"))
print("served header     :", served)
print("-" * 70)
print(d["choices"][0]["message"]["content"])
Path(HERE / "astra-response.md").write_text(
    "# Astra consult — J_W1 slit\n\n"
    "served model: %s\n\n%s\n"
    % (d.get("model") or served, d["choices"][0]["message"]["content"]))
