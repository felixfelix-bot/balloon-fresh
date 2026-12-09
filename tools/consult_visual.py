#!/usr/bin/env python3
"""Send an image + question to a vision lane through the market router and print
the SERVED model id plus the answer.

Why this exists: the flat router silently substitutes a non-vision model when the
requested lane is unhealthy, and an empty answer then looks like a clean review.
This script therefore
  1. quota-gates before spending,
  2. rejects any response that is empty, too short, or says it cannot see,
  3. prints the served model id from the RESPONSE (an alias is not a model),
  4. writes the full exchange to a JSON artifact for later audit.

Usage:
  consult_visual.py IMAGE "question" [--lane kimi-k3] [--out FILE]

Exit codes: 0 verdict obtained | 2 no vision lane answered | 3 quota blocked.
"""
import re
import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROUTER = os.environ.get("VISUAL_ROUTER", "http://127.0.0.1:9099/v1/chat/completions")
GATE = os.environ.get(
    "VISUAL_GATE", os.path.expanduser("~/.hermes/profiles/manager/scripts/zai-quota-gate.sh"))
# Ordered: cheapest vision-capable lanes first. Astra (gpt-6-astra) is the design
# oracle when its lane is healthy; kimi-k3 / minimax are the standing fallbacks.
DEFAULT_LANES = ["kimi-k3", "kimi-k3:cloud", "glm-4.6v", "gpt-6-astra", "minimax-m3:cloud"]
# Phrases that mean "I was not given an image". Matched as REGEXES, not substrings,
# because the bare substring "no image" also matches a correct answer such as
# "there is no image noise around the via; copper is continuous" -- which flipped a
# good reply into a blindness failure and exited 2 with no artifact. That is the
# exact silent-blindness this tool exists to prevent, so the guard matches the
# *claim of absence*, and the noun must be the attachment ("image"/"attachment"/
# "picture") not a compound like "image noise".
CANNOT_SEE_PATTERNS = (
    r"\bno\s+(?:image|picture|attachment)\s+(?:was\s+)?(?:provided|attached|included|supplied|given)\b",
    # bare "no image" only when the noun ENDS the phrase: "no image." / "no image here"
    # are claims of absence, but "no image noise" is a statement about the board.
    r"\bno\s+(?:image|picture|attachment)\b(?!\s+[a-z])",
    r"\bcannot\s+see\s+(?:any\s+|an?\s+|the\s+)?(?:image|picture|attachment)\b",
    r"\bcan'?t\s+see\s+(?:any\s+|an?\s+|the\s+)?(?:image|picture|attachment)\b",
    r"\bunable\s+to\s+(?:see|view)\s+(?:the\s+|an?\s+|any\s+)?(?:image|picture|attachment)\b",
    r"\bnot\s+able\s+to\s+view\s+(?:the\s+|an?\s+|any\s+)?(?:image|picture|attachment)\b",
    r"\b(?:i\s+)?don'?t\s+see\s+(?:an?\s+|any\s+|the\s+)?(?:image|picture|attachment)\b",
    r"\bno\s+image\s+(?:is\s+)?attached\b",
)
CANNOT_SEE_RE = re.compile("|".join(CANNOT_SEE_PATTERNS), re.IGNORECASE)


def quota_blocked() -> bool:
    try:
        r = subprocess.run(["bash", GATE], capture_output=True, text=True, timeout=90)
    except Exception:
        return True
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode != 0 or "BLOCK" in out


MIME_BY_SUFFIX = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                  ".webp": "image/webp", ".gif": "image/gif"}


def image_mime(path: str) -> str:
    """Real type, sniffed from the magic bytes first and the suffix only as fallback.

    The tool used to hardcode data:image/png for every input, so a JPEG was sent
    labelled PNG. Readers that trust the media type rather than sniffing the payload
    will refuse or mis-handle that, and it is a one-line lie in the request.
    """
    with open(path, "rb") as fh:
        head = fh.read(12)
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head.startswith(b"GIF8"):
        return "image/gif"
    return MIME_BY_SUFFIX.get(os.path.splitext(path)[1].lower(), "application/octet-stream")


def encode(path: str) -> str:
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def ask(lane: str, image_b64: str, question: str, max_tokens: int, mime: str = "image/png"):
    body = {
        "model": lane,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64," + image_b64}},
        ]}],
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        ROUTER, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        payload = json.loads(resp.read())
    served = payload.get("model") or ""
    msg = (payload.get("choices") or [{}])[0].get("message") or {}
    text = (msg.get("content") or "").strip()
    return served, text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("question")
    ap.add_argument("--lane", action="append", default=None,
                    help="lane to try; repeatable. Defaults to the built-in list.")
    ap.add_argument("--max-tokens", type=int, default=1800)
    ap.add_argument("--out", default=None, help="JSON artifact path")
    args = ap.parse_args()

    image = os.path.expanduser(args.image)
    if not os.path.exists(image):
        print(f"REFUSE: image not found: {image}", file=sys.stderr)
        return 2
    if quota_blocked():
        print("BLOCKED: quota gate refused", file=sys.stderr)
        return 3

    lanes = args.lane or DEFAULT_LANES
    b64 = encode(image)
    mime = image_mime(image)
    out_path = args.out or os.path.join(
        os.path.expanduser("~/reports"), "visual-consults",
        f"{time.strftime('%Y%m%dT%H%M%S')}-{os.path.basename(image)}.json")
    # os.path.dirname("bare.json") is "" and os.makedirs("") raises
    # FileNotFoundError: [Errno 2] No such file or directory: ''. A bare filename is
    # legitimate (write next to cwd), so only create a parent when there is one.
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    attempts = []
    for lane in lanes:
        try:
            served, text = ask(lane, b64, args.question, args.max_tokens, mime)
        except urllib.error.HTTPError as exc:
            attempts.append({"lane": lane, "error": f"HTTP {exc.code}"})
            continue
        except Exception as exc:  # timeouts, connection errors
            attempts.append({"lane": lane, "error": str(exc)[:200]})
            continue
        low = text.lower()
        blind = bool(CANNOT_SEE_RE.search(low))
        usable = bool(text) and len(text) >= 60 and not blind
        attempts.append({"lane": lane, "served_model": served, "chars": len(text),
                         "useful": usable, "answer": text})
        if usable:
            artifact = {"image": image, "question": args.question,
                        "served_model": served, "lane_requested": lane,
                        "answer": text, "attempts": attempts,
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
            with open(out_path, "w") as fh:
                json.dump(artifact, fh, indent=2)
            print(f"served_model: {served}")
            print(f"artifact: {out_path}")
            print("---")
            print(text)
            return 0

    with open(out_path, "w") as fh:
        json.dump({"image": image, "question": args.question, "attempts": attempts,
                   "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, fh, indent=2)
    print("NO_VISION_LANE: no usable answer; see " + out_path, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
