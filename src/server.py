"""Minimal stdlib HTTP bridge between the browser mockup pages and the engine.

Run from the repo root:

    python3 -m src.server          # serves on http://127.0.0.1:8000
    python3 -m src.server 8765     # custom port

Endpoints:
    GET  /            -> goal_pool.html (the app home; other root *.html served by name)
    POST /intake      -> runs GameMaster.run_intake, returns {a2ui, trajectory, summary, tasks}
    POST /reflection  -> runs GameMaster.run_reflection, returns {a2ui, trajectory, summary}

There is no framework here on purpose: the project ships with an empty
requirements.txt, so this uses only http.server from the standard library.
"""

import json
import os
import re
import sys
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit, quote

from src.game_master import GameMaster
from src import llm
from src import security

HOME_PAGE = "add_goal.html"   # the app starts on goal creation; logic flows out from there

# ---- Google sign-in + per-user data storage ----------------------------------
# Each signed-in user's app data is stored server-side in user_data/<google-sub>.json,
# so multiple people using the same server keep their goals/tasks/experience separate.
USER_DATA_DIR = os.path.join(os.getcwd(), "user_data")
# The OAuth Client ID that tokens must be issued for (must match auth.js). A Client ID
# is public (not a secret), so it's fine to bake in as the default; override via env to
# use a different Google project.
GOOGLE_CLIENT_ID = os.environ.get(
    "GOOGLE_CLIENT_ID",
    "910458235447-36ljljup4fscd0q3m02o6aqou5ake9ph.apps.googleusercontent.com",
)


def verify_google_token(token: str):
    """Verify a Google ID token via Google's tokeninfo endpoint (dependency-free).
    Returns the payload (with 'sub', 'email') if valid, else None."""
    if not token or len(token) > 4096:
        return None
    try:
        url = "https://oauth2.googleapis.com/tokeninfo?id_token=" + quote(token)
        with urllib.request.urlopen(url, timeout=8) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None
    # Audience must match our client id (when configured), and the token must be current.
    if GOOGLE_CLIENT_ID and data.get("aud") != GOOGLE_CLIENT_ID:
        return None
    try:
        if int(data.get("exp", 0)) < time.time():
            return None
    except (TypeError, ValueError):
        return None
    if not data.get("sub"):
        return None
    return data


def _user_path(sub: str):
    """Safe per-user data file path (Google subject ids are numeric)."""
    safe = re.sub(r"[^0-9]", "", sub or "")
    return os.path.join(USER_DATA_DIR, safe + ".json") if safe else None


def load_user_state(sub: str) -> dict:
    path = _user_path(sub)
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_user_state(sub: str, data: dict):
    path = _user_path(sub)
    if not path:
        return
    os.makedirs(USER_DATA_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def _unwrap(a2ui_block: str) -> dict:
    """Strips the <a2ui-json>...</a2ui-json> wrapper and parses the inner layout."""
    inner = a2ui_block.strip()
    prefix, suffix = "<a2ui-json>", "</a2ui-json>"
    if inner.startswith(prefix):
        inner = inner[len(prefix):]
    if inner.endswith(suffix):
        inner = inner[:-len(suffix)]
    return json.loads(inner)


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, path):
        try:
            with open(path, "rb") as f:
                body = f.read()
        except FileNotFoundError:
            self.send_error(404, f"{path} not found (run from the repo root)")
            return
        ctype = "application/javascript; charset=utf-8" if path.endswith(".js") else "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if not length:
            return {}
        # Guardrail: refuse oversized bodies before reading them into memory.
        if length > security.MAX_BODY_BYTES:
            self._oversized = True
            try:
                self.rfile.read(min(length, security.MAX_BODY_BYTES))  # drain a bounded chunk
            except Exception:
                pass
            return {}
        try:
            return json.loads(self.rfile.read(length))
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        # Strip any query string (e.g. goal_detail.html?id=123) before routing.
        path = self.path.split("?", 1)[0]
        query = parse_qs(urlsplit(self.path).query)
        if path in ("/", "/index.html"):
            self._send_html(HOME_PAGE)
        elif path == "/models":
            provider = (query.get("provider") or [None])[0]
            key = (query.get("key") or [None])[0]
            self._send_json({
                "provider": llm.normalize_provider(provider),
                "models": llm.list_models(provider, key),
                "default": llm.default_model(provider),
                "enabled": llm.is_enabled(provider, key),
            })
        elif path == "/test_model":
            provider = (query.get("provider") or [None])[0]
            model = (query.get("model") or [None])[0]
            key = (query.get("key") or [None])[0]
            self._send_json(llm.ping(provider, model, key))
        elif path == "/state":
            # Return the signed-in user's saved app data (keyed by Google account).
            token = (query.get("token") or [None])[0]
            claims = verify_google_token(token)
            if not claims:
                self._send_json({"error": "UNAUTHORIZED"}, status=401)
                return
            self._send_json({"data": load_user_state(claims["sub"]), "email": claims.get("email")})
        elif path.endswith(".html") or path.endswith(".js"):
            # Serve the hand-built mockup pages and the shared agent.js from the repo
            # root. Restrict to a bare top-level filename (no traversal).
            name = path.lstrip("/")
            if "/" in name or ".." in name:
                self.send_error(404)
            else:
                self._send_html(name)
        else:
            self.send_error(404)

    def do_POST(self):
        self._oversized = False
        data = self._read_body()
        if getattr(self, "_oversized", False):
            self._send_json({"error": "PAYLOAD_TOO_LARGE",
                             "message": "Request body exceeds the size limit."}, status=413)
            return
        try:
            if self.path == "/state":
                # Save the signed-in user's app data (keyed by their Google account).
                claims = verify_google_token(data.get("token"))
                if not claims:
                    self._send_json({"error": "UNAUTHORIZED"}, status=401)
                    return
                body = data.get("data")
                if not isinstance(body, dict):
                    body = {}
                save_user_state(claims["sub"], body)
                self._send_json({"ok": True})
            elif self.path == "/intake":
                gm = GameMaster()
                result = gm.run_intake(
                    goal_statement=data.get("goal_statement", ""),
                    deadline=data.get("deadline") or "unlimited",
                    max_hours_per_week=float(data.get("max_hours_per_week") or 10),
                    max_hours_per_day=float(data.get("max_hours_per_day") or 2),
                    user_level=data.get("user_level"),
                    provider=data.get("provider") or None,
                    model=data.get("model") or None,
                    api_key=data.get("api_key") or None,
                )
                if result.get("generation_failed") or not result.get("decomposed_tasks"):
                    self._send_json({
                        "error": "GENERATION_UNAVAILABLE",
                        "message": "Couldn't generate tasks right now — the AI request limit "
                                   "may have been reached (or no API key is set). "
                                   "Please wait a minute and try again.",
                    }, status=503)
                    return
                self._send_json({
                    "a2ui": _unwrap(result["a2ui_block"]),
                    "trajectory": gm.get_trajectory(),
                    "tasks": result.get("decomposed_tasks", []),
                    "summary": {
                        "refined_goal": result.get("refined_goal"),
                        "goal_classification": result.get("goal_classification"),
                        "user_intent": result.get("user_intent"),
                        "cadence": result.get("cadence"),
                        "total_estimated_hours": result.get("total_estimated_hours"),
                    },
                })
            elif self.path == "/reflection":
                gm = GameMaster()
                report = {
                    "actual_time_minutes": int(data.get("actual_time_minutes") or 0),
                    "reported_score": int(data.get("reported_score") or 100),
                    "user_sentiment": data.get("user_sentiment", ""),
                    "user_modified_goal": data.get("user_modified_goal", ""),
                }
                completed = data.get("completed_titles") or []
                if not isinstance(completed, list):
                    completed = []
                result = gm.run_reflection(
                    current_user_level=data.get("current_user_level") or "intermediate",
                    assigned_quest_estimate_minutes=int(data.get("assigned_quest_estimate_minutes") or 45),
                    reflection_report=report,
                    goal_statement=data.get("goal_statement"),
                    completed_titles=[str(t) for t in completed],
                    goal_type=data.get("goal_type") or None,
                    provider=data.get("provider") or None,
                    model=data.get("model") or None,
                    api_key=data.get("api_key") or None,
                )
                self._send_json({
                    "a2ui": _unwrap(result["a2ui_block"]),
                    "trajectory": gm.get_trajectory(),
                    "tasks": result.get("recalibrated_tasks", []),
                    "generation_ok": bool(result.get("generation_ok")),
                    "message": None if result.get("generation_ok") else
                        "Couldn't generate next tasks — the AI request limit may have been "
                        "reached. Your task is still marked complete; try again later.",
                    "summary": {
                        "new_user_level": result.get("new_user_level"),
                    },
                })
            elif self.path == "/chat":
                gm = GameMaster()
                result = gm.run_chat(
                    goal_statement=data.get("goal_statement", ""),
                    messages=data.get("messages") or [],
                    current_tasks=data.get("current_tasks") or [],
                    user_level=data.get("user_level"),
                    experience=data.get("experience") or None,
                    provider=data.get("provider") or None,
                    model=data.get("model") or None,
                    api_key=data.get("api_key") or None,
                )
                if not result or not result.get("reply"):
                    self._send_json({
                        "error": "GENERATION_UNAVAILABLE",
                        "message": "Couldn't reach the model — the request limit may have been "
                                   "reached (or no API key is set). Please try again.",
                    }, status=503)
                    return
                self._send_json({
                    "reply": result["reply"],
                    "actions": result.get("actions", []),
                    "goal_type": result.get("goal_type"),
                    "tags": result.get("tags", []),
                })
            elif self.path == "/classify_experience":
                gm = GameMaster()
                known = data.get("known_tags") or []
                if not isinstance(known, list):
                    known = []
                result = gm.run_classify_experience(
                    text=data.get("text", ""),
                    known_tags=[str(t) for t in known],
                    provider=data.get("provider") or None,
                    model=data.get("model") or None,
                    api_key=data.get("api_key") or None,
                )
                if not result or not result.get("tag"):
                    self._send_json({
                        "error": "GENERATION_UNAVAILABLE",
                        "message": "Couldn't classify that — the request limit may have been "
                                   "reached (or no API key is set). Please try again.",
                    }, status=503)
                    return
                self._send_json({"tag": result["tag"], "summary": result.get("summary", "")})
            elif self.path == "/chat_experience":
                gm = GameMaster()
                cats = data.get("categories") or []
                if not isinstance(cats, list):
                    cats = []
                result = gm.run_chat_experience(
                    messages=data.get("messages") or [],
                    categories=[str(t) for t in cats],
                    skills=data.get("skills") or [],
                    provider=data.get("provider") or None,
                    model=data.get("model") or None,
                    api_key=data.get("api_key") or None,
                )
                if not result or not result.get("reply"):
                    self._send_json({
                        "error": "GENERATION_UNAVAILABLE",
                        "message": "Couldn't reach the model — the request limit may have been "
                                   "reached (or no API key is set). Please try again.",
                    }, status=503)
                    return
                self._send_json({"reply": result["reply"], "actions": result.get("actions", [])})
            elif self.path == "/agent_chat":
                gm = GameMaster()
                # Validate/clip all untrusted inputs before they reach the prompt.
                result = gm.run_agent_chat(
                    messages=security.clean_messages(data.get("messages")),
                    goal_title=security.clean_field(data.get("goal_title")) or None,
                    current_tasks=security.clean_task_list(data.get("current_tasks")),
                    skills=security.clean_skill_list(data.get("skills")),
                    situation=security.clean_field(data.get("situation"), security.MAX_SITUATION_CHARS) or None,
                    daily_planner=bool(data.get("daily_planner")),
                    goal_titles=security.clean_str_list(data.get("goal_titles")),
                    provider=data.get("provider") or None,
                    model=data.get("model") or None,
                    api_key=data.get("api_key") or None,
                )
                if not result or not result.get("reply"):
                    self._send_json({
                        "error": "GENERATION_UNAVAILABLE",
                        "message": "Couldn't reach the model — the request limit may have been "
                                   "reached (or no API key is set). Please try again.",
                    }, status=503)
                    return
                self._send_json({
                    "reply": result["reply"],
                    "actions": result.get("actions", []),
                    "goal_type": result.get("goal_type"),
                    "tags": result.get("tags", []),
                    "agent": result.get("agent"),
                })
            else:
                self.send_error(404)
        except Exception as exc:  # surface engine errors to the browser instead of a blank 500
            # Redact anything key-shaped (e.g. a provider URL embedding ?key=...).
            self._send_json({"error": security.redact_secrets(f"{type(exc).__name__}: {exc}")}, status=500)

    def log_message(self, *args):
        pass  # keep the console quiet; the page shows what happened


def _lan_ip():
    """Best-effort primary LAN IP (no packets actually sent)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def main(port: int = 8000, host: str = "127.0.0.1"):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Goal Keeper A2UI app running at http://{host}:{port}  (Ctrl+C to stop)")
    if host in ("0.0.0.0", "::"):
        # Bound to all interfaces — reachable from other devices on the same network.
        print(f"  LAN access: http://{_lan_ip()}:{port}  (same Wi-Fi/network; HTTP, not HTTPS)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()


if __name__ == "__main__":
    import os
    _port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    # Host from arg 2 or GOALKEEPER_HOST env; default 127.0.0.1 (localhost-only).
    _host = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("GOALKEEPER_HOST", "127.0.0.1")
    main(_port, _host)
