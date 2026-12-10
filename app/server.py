"""Local HTTP server for the IR simulator."""
import http.server
import json
import mimetypes
import os
import sys
import threading
import urllib.parse

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(APP_DIR)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from engine import load_scenarios, start_session, apply_choice, score_outcome, get_node  # noqa: E402
from db import init_db, create_session, get_session, update_session, record_decision, list_sessions, delete_session  # noqa: E402
from export import to_markdown, to_json  # noqa: E402

STATIC_DIR = os.path.join(PROJECT_ROOT, "static")
KNOWLEDGE_DIR = os.path.join(PROJECT_ROOT, "knowledge")
HOST = os.environ.get("CYBERSIM_HOST", "127.0.0.1")
# Prefer the explicit CyberSim port; fall back to the platform-provided PORT
# (Render, Railway, Fly and most PaaS hosts inject PORT).
PORT = int(os.environ.get("CYBERSIM_PORT") or os.environ.get("PORT") or "8123")


def _json(handler, status, obj):
    data = json.dumps(obj).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def _read_body(handler):
    n = int(handler.headers.get("Content-Length", "0"))
    if n <= 0:
        return {}
    raw = handler.rfile.read(n)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return {}


def _safe_path(base, rel):
    rel = rel.lstrip("/")
    full = os.path.realpath(os.path.join(base, rel))
    if not (full == os.path.realpath(base) or full.startswith(os.path.realpath(base) + os.sep)):
        return None
    return full


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[cybersim] %s - %s\n" % (self.address_string(), fmt % args))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/status":
            _json(self, 200, {"ok": True, "scenarios": len(load_scenarios()), "version": "1.0"})
            return
        if path == "/api/scenarios":
            out = []
            for sid, s in load_scenarios().items():
                out.append({
                    "id": s["id"], "title": s["title"], "category": s.get("category"),
                    "difficulty": s.get("difficulty"), "estimatedMinutes": s.get("estimatedMinutes"),
                    "summary": s.get("summary"), "tags": s.get("tags", []),
                    "questions": sum(1 for n in s.get("nodes", {}).values() if n.get("type") == "decision"),
                })
            _json(self, 200, out)
            return
        if path.startswith("/api/scenarios/"):
            sid = urllib.parse.unquote(path[len("/api/scenarios/"):])
            s = load_scenarios().get(sid)
            if s is None:
                _json(self, 404, {"error": "scenario not found"})
                return
            _json(self, 200, s)
            return
        if path == "/api/sessions":
            # enrich with title
            scs = load_scenarios()
            lst = list_sessions()
            for item in lst:
                s = scs.get(item["scenarioId"])
                item["title"] = s["title"] if s else item["scenarioId"]
            _json(self, 200, lst)
            return
        if path.startswith("/api/session/"):
            rest = path[len("/api/session/"):]
            # handle export suffixes
            sid = rest
            export_md = False
            export_json = False
            if rest.endswith("/export.md"):
                sid = rest[:-len("/export.md")]
                export_md = True
            elif rest.endswith("/export.json"):
                sid = rest[:-len("/export.json")]
                export_json = True
            state = get_session(sid)
            if state is None:
                _json(self, 404, {"error": "session not found"})
                return
            sc = load_scenarios().get(state["scenarioId"], {})
            if export_md:
                md = to_markdown(state, sc)
                data = md.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="session-%s.md"' % sid)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if export_json:
                j = to_json(state, sc)
                data = json.dumps(j, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="session-%s.json"' % sid)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            _json(self, 200, {"state": state, "scenario": {"id": sc.get("id"), "title": sc.get("title"),
                                                          "category": sc.get("category"),
                                                          "difficulty": sc.get("difficulty")}})
            return

        # static / knowledge
        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            fpath = _safe_path(STATIC_DIR, rel)
            if fpath and os.path.isfile(fpath):
                self._serve_file(fpath)
                return
        if path.startswith("/knowledge/"):
            rel = path[len("/knowledge/"):]
            fpath = _safe_path(KNOWLEDGE_DIR, rel)
            if fpath and os.path.isfile(fpath):
                self._serve_file(fpath)
                return
        if path == "/" or path == "/index.html":
            fpath = os.path.join(STATIC_DIR, "index.html")
            if os.path.isfile(fpath):
                self._serve_file(fpath)
                return
        if path == "/favicon.ico":
            fpath = os.path.join(STATIC_DIR, "favicon.svg")
            if os.path.isfile(fpath):
                self._serve_file(fpath)
                return
        # Serve any other static asset from STATIC_DIR (e.g. Vite /assets/*)
        rel = path.lstrip("/")
        fpath = _safe_path(STATIC_DIR, rel)
        if fpath and os.path.isfile(fpath):
            self._serve_file(fpath)
            return
        # SPA fallback: serve index.html for client-side routes
        fpath = os.path.join(STATIC_DIR, "index.html")
        if os.path.isfile(fpath) and not path.startswith("/api/"):
            self._serve_file(fpath)
            return
        _json(self, 404, {"error": "not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path == "/api/session/start":
            body = _read_body(self)
            sid = body.get("scenarioId")
            if not sid:
                _json(self, 400, {"error": "scenarioId required"})
                return
            try:
                state = start_session(sid)
            except KeyError as e:
                _json(self, 404, {"error": str(e)})
                return
            try:
                create_session(state)
            except Exception as e:
                _json(self, 500, {"error": "db error: %s" % e})
                return
            sc = load_scenarios().get(sid, {})
            node = get_node(sc, state["currentNode"])
            _json(self, 200, {"sessionId": state["sessionId"], "node": node, "scores": state["scores"],
                             "status": state["status"]})
            return
        if path.startswith("/api/session/") and path.endswith("/choose"):
            sid = path[len("/api/session/"):-len("/choose")]
            state = get_session(sid)
            if state is None:
                _json(self, 404, {"error": "session not found"})
                return
            body = _read_body(self)
            choice_id = body.get("choiceId")
            if not choice_id:
                _json(self, 400, {"error": "choiceId required"})
                return
            sc = load_scenarios().get(state["scenarioId"], {})
            prev_node = state["currentNode"]
            try:
                new_state, feedback, outcome = apply_choice(state, choice_id)
            except ValueError as e:
                _json(self, 400, {"error": str(e)})
                return
            try:
                update_session(new_state)
                node = sc["nodes"].get(prev_node, {})
                eff = {}
                bp = False
                for c in node.get("choices", []):
                    if c.get("id") == choice_id:
                        eff = c.get("effects", {})
                        bp = bool(c.get("bestPractice", False))
                record_decision(sid, prev_node, choice_id, eff, feedback)
            except Exception as e:
                _json(self, 500, {"error": "db error: %s" % e})
                return
            nxt = new_state["currentNode"]
            node_obj = get_node(sc, nxt) if nxt else None
            resp = {"node": node_obj, "feedback": feedback, "scores": new_state["scores"],
                    "status": new_state["status"], "bestPractice": bp}
            if outcome is not None:
                resp["outcome"] = outcome
            _json(self, 200, resp)
            return
        _json(self, 404, {"error": "not found"})

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/session/"):
            sid = path[len("/api/session/"):]
            ok = delete_session(sid)
            _json(self, 200 if ok else 404, {"deleted": ok})
            return
        _json(self, 404, {"error": "not found"})

    def _serve_file(self, fpath):
        ctype, _ = mimetypes.guess_type(fpath)
        if ctype is None:
            ctype = "application/octet-stream"
        try:
            with open(fpath, "rb") as fh:
                data = fh.read()
        except OSError:
            _json(self, 404, {"error": "not found"})
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run():
    init_db()
    load_scenarios()
    httpd = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
    print("CyberSim running at http://%s:%d" % (HOST, PORT))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    run()
