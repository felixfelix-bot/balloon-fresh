#!/usr/bin/python3
"""Ask Astra (gpt-6-astra) about the J_W1 slit.

Read-only consultant. Sends the rendered figure plus the measured geometry and
asks for a spatial verdict. Records the SERVED model id, because an alias is not
a model (AGENTS.md, standing authority section).
"""
import base64
import json
import os
import hashlib
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
PNG = HERE / "notch-geometry.png"
URL = os.environ.get("ASTRA_API_URL", "http://127.0.0.1:9099/v1/chat/completions")
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "astra-visual-review.md"
if OUT.exists():
    sys.exit("Refusing to overwrite review: %s" % OUT)

b64 = base64.b64encode(PNG.read_bytes()).decode()

QUESTION = """Review the attached diagram for readability, geometry annotation and arithmetic.
This is a schematic rendering of J_W1 CAD geometry, not fabrication approval.
Four closed contour segments are 0.500 mm across y and 6.000 mm along x;
x=0 coincides with the board outline, which does not prove a valid open notch.
Pads 2/3 are centred y=-0.9/+0.9, height 1.2 mm. Their inner edges are +/-0.3;
contour edges are +/-0.25: copper-to-cut = 0.05, copper separation = 0.60 mm.
Hub thickness 1.6 mm is out of this plan view; wing panel CAD thickness is 0.8,
not qualified tab thickness. Negative clearance arithmetic applies only to insertion.
Check the gap indicators, width/depth labels, substrate shading and text collisions.
Do not infer isolation purpose or rule out insertion from flanking pads.
This review does not choose design authority: ADR092 in separate PR815 records
Option A 1.2 x 6 mm NPTH notch for 0.8 mm tab, not implemented in this CAD.
End with VERDICT: APPROVED / CHANGES_REQUESTED / PARTIAL for the diagram only.
Under 350 words."""

payload = {
    "model": "gpt-6-astra",
    "messages": [{
        "role": "user",
        "content": [
            {"type": "text", "text": QUESTION},
            {"type": "image_url",
             "image_url": {"url": "data:image/png;base64," + b64}},
        ],
    }],
    "max_tokens": 20000,
}

req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
                             headers={"Content-Type": "application/json",
                                      **({"Authorization": "Bearer " + os.environ["ASTRA_API_KEY"]}
                                         if os.environ.get("ASTRA_API_KEY") else {})})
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
if d.get("model") != "gpt-6-astra":
    sys.exit("served_model_mismatch: review invalid")
if d["choices"][0].get("finish_reason") == "length":
    sys.exit("Truncated review: not accepted")
answer = d["choices"][0]["message"]["content"]
if not answer:
    sys.exit("Empty review: not accepted")
with OUT.open("x") as f:
    f.write("# Astra visual review — corrected J_W1 diagram\n\n"
            "served model: %s\n\nartifact: notch-geometry.png\n\n"
            "artifact sha256: %s\n\n%s\n"
            % (d["model"], hashlib.sha256(PNG.read_bytes()).hexdigest(), answer))
