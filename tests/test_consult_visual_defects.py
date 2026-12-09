#!/usr/bin/env python3
"""Regression tests for the two defects found in review of #474, plus the MIME bug.

Each test FAILS on the code as originally submitted:

1. `--out bare.json` (no directory component) crashed with
   ``FileNotFoundError: [Errno 2] No such file or directory: ''`` because
   ``os.makedirs(os.path.dirname("bare.json"))`` was called with an empty dirname.

2. The blindness guard contained the bare substring ``"no image"``, so a CORRECT
   answer such as "There is no image noise around the via; copper is continuous"
   was classified blind: the lane was abandoned and the tool exited 2 with no
   artifact. That is the exact failure the tool exists to prevent, inverted.

3. Every image was sent as ``data:image/png`` regardless of the real type, so a
   JPEG was mislabelled.
"""
import json
import os
import stat
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), "tools", "consult_visual.py")

LONG = ("The stub is continuous with the pad and reaches the via annular ring; "
        "it keeps clear of the neighbouring three-pad group and shows only a "
        "small neck at the pad exit.")

# A correct answer that contains the phrase the old guard rejected.
GOOD_WITH_NO_IMAGE_WORDING = (
    "There is no image noise around the via; the copper stub is continuous with "
    "the pad and reaches the annular ring, keeping clearance from the adjacent "
    "three-pad group throughout the run.")


class _Handler(BaseHTTPRequestHandler):
    response = {}
    received = []
    status = 200

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        _Handler.received.append(json.loads(self.rfile.read(n)))
        payload = json.dumps(_Handler.response).encode()
        self.send_response(_Handler.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *a, **k):
        pass


@pytest.fixture
def router():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/v1/chat/completions"
    server.shutdown()


@pytest.fixture
def gate_allow(tmp_path):
    p = tmp_path / "gate.sh"
    p.write_text("#!/bin/sh\nexit 0\n")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


def _png(tmp_path, name="board.png"):
    data = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
                         "890000000a49444154789c6300010000050001"
                         "0d0a2db40000000049454e44ae426082")
    p = tmp_path / name
    p.write_bytes(data)
    return str(p)


def _run(router_url, gate, image, out, cwd=None):
    env = dict(os.environ, VISUAL_ROUTER=router_url, VISUAL_GATE=gate)
    return subprocess.run([sys.executable, TOOL, image, "Is this copper continuous?",
                           "--out", out], capture_output=True, text=True, env=env,
                          timeout=120, cwd=cwd)


def _answer(text, model="gpt-6-astra"):
    return {"model": model, "choices": [{"message": {"role": "assistant", "content": text}}]}


# ── defect 1: bare --out ────────────────────────────────────────────────────
def test_bare_out_filename_does_not_crash(router, gate_allow, tmp_path):
    """os.path.dirname("bare.json") == "" must not reach os.makedirs."""
    _Handler.status = 200
    _Handler.response = _answer(LONG)
    workdir = tmp_path / "cwd"
    workdir.mkdir()
    r = _run(router, gate_allow, _png(tmp_path), "bare.json", cwd=str(workdir))
    assert r.returncode == 0, f"crashed: {r.stderr[-400:]}"
    assert (workdir / "bare.json").exists(), "artifact must be written next to cwd"
    assert "served_model:" in r.stdout


# ── defect 2: "no image" false positive ─────────────────────────────────────
def test_correct_answer_mentioning_no_image_noise_is_accepted(router, gate_allow, tmp_path):
    _Handler.status = 200
    _Handler.response = _answer(GOOD_WITH_NO_IMAGE_WORDING)
    out = tmp_path / "ok.json"
    r = _run(router, gate_allow, _png(tmp_path), str(out))
    assert r.returncode == 0, (
        "a correct answer containing 'no image noise' must not be judged blind; "
        f"got rc={r.returncode} stderr={r.stderr[-300:]}")
    art = json.loads(out.read_text())
    assert art["served_model"] == "gpt-6-astra"


def test_genuinely_blind_answer_is_still_rejected(router, gate_allow, tmp_path):
    """The fix must not disable the guard it fixes."""
    for blind in ("I cannot see any image in this request, so I cannot answer.",
                  "No image was provided in this message.",
                  "There is no image attached to your request.",
                  "I don't see an image here."):
        _Handler.status = 200
        _Handler.response = _answer(blind)
        r = _run(router, gate_allow, _png(tmp_path), str(tmp_path / "b.json"))
        assert r.returncode == 2, f"blind answer accepted: {blind!r}"


# ── defect 3: MIME type ─────────────────────────────────────────────────────
def test_jpeg_is_labelled_jpeg_not_png(router, gate_allow, tmp_path):
    _Handler.received.clear()
    _Handler.status = 200
    _Handler.response = _answer(LONG)
    jpg = tmp_path / "board.jpg"
    jpg.write_bytes(b"\xff\xd8\xff\xe0" + b"\x00" * 64)
    r = _run(router, gate_allow, str(jpg), str(tmp_path / "j.json"))
    assert r.returncode == 0, r.stderr[-300:]
    url = _Handler.received[-1]["messages"][0]["content"][1]["image_url"]["url"]
    assert url.startswith("data:image/jpeg;base64,"), f"mislabelled: {url[:40]}"
