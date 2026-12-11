#!/usr/bin/env python3
"""Describe images with a vision model.

Two providers:
  gemini      direct Google Gemini API (needs GEMINI_API_KEY or --gemini-key)
  omniroute   OpenAI-compatible gateway at http://localhost:20128/v1

With --provider auto (the default) it falls back from one provider to the
other when the first one fails (dead key, quota, server down).

Usage:
    GEMINI_API_KEY=... python3 tools/describe_image.py path/to/screenshot.png
    python3 tools/describe_image.py a.jpg --gemini-key KEY
    python3 tools/describe_image.py a.jpg b.png --prompt "What is broken in this UI?"
    python3 tools/describe_image.py img.png --model provider/model
    python3 tools/describe_image.py --list-models

Environment:
    GEMINI_API_KEY       enables the direct Gemini provider
    GEMINI_MODEL         default: gemini-3.5-flash
    OMNIROUTE_BASE_URL   default: http://localhost:20128/v1
    OMNIROUTE_API_KEY    Bearer token for OmniRoute (default: "local")
    VISION_MODEL         default OmniRoute model id (provider/model)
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
DEFAULT_GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
DEFAULT_PROMPT = "Describe this image in full detail. Quote any text you see exactly."


def _die(msg, code=1):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)


def _post_json(url, payload, headers=None, timeout=180):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_json(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def read_image(path):
    """Return (mime, base64) for an image file."""
    if not os.path.isfile(path):
        _die("no such file: %s" % path)
    mime, _ = mimetypes.guess_type(path)
    if mime is None or not mime.startswith("image/"):
        mime = "image/png"
    with open(path, "rb") as fh:
        return mime, base64.b64encode(fh.read()).decode("ascii")


# ---------------------------------------------------------------- gemini
def gemini_describe(paths, prompt, key, model):
    parts = [{"text": prompt}]
    for path in paths:
        mime, b64 = read_image(path)
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s" % (model, key)
    try:
        data = _post_json(url, {"contents": [{"parts": parts}]})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        raise RuntimeError("Gemini HTTP %s: %s" % (exc.code, body[:300]))
    except urllib.error.URLError as exc:
        raise RuntimeError("cannot reach Gemini (%s)" % exc)
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise RuntimeError("unexpected Gemini response: " + json.dumps(data)[:300])


def gemini_list_models(key):
    data = _get_json("https://generativelanguage.googleapis.com/v1beta/models?key=" + key)
    for m in data.get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            print(m["name"].replace("models/", ""))


# ------------------------------------------------------------- omniroute
def omniroute_list_models(base, key):
    try:
        data = _get_json(base + "/models", {"Authorization": "Bearer " + key})
    except urllib.error.URLError as exc:
        _die(
            "cannot reach OmniRoute at %s (%s). Start it with: "
            "cd /home/living_paradox/omniroute && npm run dev" % (base, exc)
        )
    models = data.get("data", [])
    if not models:
        print("(no models connected yet - add a provider in the OmniRoute dashboard)")
    for m in models:
        print(m.get("id"))


def omniroute_describe(paths, prompt, model, base, key):
    content = [{"type": "text", "text": prompt}]
    for path in paths:
        mime, b64 = read_image(path)
        content.append({"type": "image_url", "image_url": {"url": "data:%s;base64,%s" % (mime, b64)}})
    try:
        data = _post_json(base + "/chat/completions",
                          {"model": model, "messages": [{"role": "user", "content": content}]},
                          {"Authorization": "Bearer " + key})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        raise RuntimeError("OmniRoute HTTP %s: %s" % (exc.code, body[:300]))
    except urllib.error.URLError as exc:
        raise RuntimeError("cannot reach OmniRoute at %s (%s)" % (base, exc))
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("no completion returned: " + json.dumps(data)[:300])
    return choices[0].get("message", {}).get("content") or ""


def main():
    ap = argparse.ArgumentParser(description="Describe images with a vision model.")
    ap.add_argument("images", nargs="*", help="image file paths")
    ap.add_argument("--provider", choices=["auto", "gemini", "omniroute"], default="auto")
    ap.add_argument("--gemini-key", default=os.environ.get("GEMINI_API_KEY"))
    ap.add_argument("--gemini-model", default=DEFAULT_GEMINI_MODEL)
    ap.add_argument("--model", default=os.environ.get("VISION_MODEL"),
                    help="OmniRoute model id (provider/model) as shown by --list-models")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--base-url", default=DEFAULT_BASE)
    ap.add_argument("--api-key", default=DEFAULT_KEY)
    ap.add_argument("--list-models", action="store_true", help="list models (OmniRoute, or Gemini with a key)")
    args = ap.parse_args()

    has_gemini = bool(args.gemini_key)
    has_omni = bool(args.model)

    if args.list_models:
        if has_gemini and args.provider in ("auto", "gemini"):
            gemini_list_models(args.gemini_key)
        else:
            omniroute_list_models(args.base_url, args.api_key)
        return
    if not args.images:
        ap.print_help()
        return

    if args.provider == "gemini":
        if not has_gemini:
            _die("no Gemini key. Pass --gemini-key or set GEMINI_API_KEY.")
        order = ["gemini"]
    elif args.provider == "omniroute":
        if not has_omni:
            _die("no model given. Pass --model (see --list-models).")
        order = ["omniroute"]
    else:  # auto: try Gemini first when available, then OmniRoute
        order = []
        if has_gemini:
            order.append("gemini")
        if has_omni:
            order.append("omniroute")
        if not order:
            _die("nothing configured. Set GEMINI_API_KEY or pass --model for OmniRoute.")

    failures = []
    for provider in order:
        try:
            if provider == "gemini":
                print(gemini_describe(args.images, args.prompt, args.gemini_key, args.gemini_model))
            else:
                print(omniroute_describe(args.images, args.prompt, args.model, args.base_url, args.api_key))
            return
        except RuntimeError as exc:
            failures.append("%s: %s" % (provider, exc))
            if len(order) > 1:
                print("warning: %s failed, trying next provider..." % provider, file=sys.stderr)
    _die("all providers failed:\n  " + "\n  ".join(failures))


if __name__ == "__main__":
    main()
