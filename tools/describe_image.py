#!/usr/bin/env python3
"""Describe images with a vision model served through OmniRoute.

OmniRoute exposes an OpenAI-compatible API, so any vision-capable model
connected there (Gemini, GPT, Claude, ...) can read images for you.

Usage:
    python3 tools/describe_image.py path/to/screenshot.png
    python3 tools/describe_image.py a.jpg b.png --prompt "What is broken in this UI?"
    python3 tools/describe_image.py img.png --model gemini/gemini-2.5-flash
    python3 tools/describe_image.py --list-models

Environment:
    OMNIROUTE_BASE_URL   default: http://localhost:20128/v1
    OMNIROUTE_API_KEY    Bearer token sent to OmniRoute (default: "local")
    VISION_MODEL         default model id (provider/model) when --model is omitted
"""
import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

DEFAULT_BASE = os.environ.get("OMNIROUTE_BASE_URL", "http://localhost:20128/v1")
DEFAULT_KEY = os.environ.get("OMNIROUTE_API_KEY", "local")
DEFAULT_PROMPT = "Describe this image in full detail. Quote any text you see exactly."


def _request(url, payload=None, key="local", timeout=180):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
        },
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _die(msg, code=1):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)


def list_models(base, key):
    try:
        data = _request(base + "/models", None, key, timeout=30)
    except urllib.error.URLError as exc:
        _die(
            "cannot reach OmniRoute at %s (%s). Is it running? Start it with: "
            "cd /home/living_paradox/omniroute && npm run dev" % (base, exc)
        )
    models = data.get("data", [])
    if not models:
        print("(no models connected yet - add a provider in the OmniRoute dashboard)")
    for m in models:
        print(m.get("id"))


def image_data_url(path):
    if not os.path.isfile(path):
        _die("no such file: %s" % path)
    mime, _ = mimetypes.guess_type(path)
    if mime is None or not mime.startswith("image/"):
        mime = "image/png"
    with open(path, "rb") as fh:
        return "data:%s;base64,%s" % (mime, base64.b64encode(fh.read()).decode("ascii"))


def main():
    ap = argparse.ArgumentParser(description="Describe images through OmniRoute.")
    ap.add_argument("images", nargs="*", help="image file paths")
    ap.add_argument("--model", default=os.environ.get("VISION_MODEL"),
                    help="model id as shown by --list-models (provider/model)")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT, help="instruction for the model")
    ap.add_argument("--base-url", default=DEFAULT_BASE)
    ap.add_argument("--api-key", default=DEFAULT_KEY)
    ap.add_argument("--list-models", action="store_true", help="list models connected to OmniRoute")
    args = ap.parse_args()

    if args.list_models:
        list_models(args.base_url, args.api_key)
        return
    if not args.images:
        ap.print_help()
        return
    if not args.model:
        _die("no model given. Pick one with --model (see --list-models) or set VISION_MODEL.")

    content = [{"type": "text", "text": args.prompt}]
    for path in args.images:
        content.append({"type": "image_url", "image_url": {"url": image_data_url(path)}})

    payload = {"model": args.model, "messages": [{"role": "user", "content": content}]}
    try:
        data = _request(args.base_url + "/chat/completions", payload, args.api_key)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:500]
        _die("OmniRoute returned HTTP %s: %s" % (exc.code, body))
    except urllib.error.URLError as exc:
        _die("cannot reach OmniRoute at %s (%s)" % (args.base_url, exc))

    choices = data.get("choices") or []
    if not choices:
        _die("no completion returned: " + json.dumps(data)[:300])
    msg = choices[0].get("message", {})
    print(msg.get("content") or "")


if __name__ == "__main__":
    main()
