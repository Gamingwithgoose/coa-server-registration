#!/usr/bin/env python3
"""Descension/CoA registration API.

Runs on the server PC next to the CoA server. Receives POST /register from
the GitHub Pages form and creates the account through the worldserver's
remote console (RA), using `account create` -- so the core itself does the
SRP6 salt/verifier work and no database access is needed here.

Config: register_config.json beside this file (see README.md). RA
credentials are read from the server's Settings/repack.json at runtime and
are never stored in this folder or sent anywhere.
"""
import json
import re
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "register_config.json").read_text(encoding="utf-8"))

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,16}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# AzerothCore account create splits args on spaces, so passwords with
# spaces cannot round-trip through RA. Reject them up front.
PASSWORD_RE = re.compile(r"^\S{6,32}$")

_attempts = {}  # ip -> [timestamps]
RATE_LIMIT = int(CONFIG.get("rate_limit_per_hour", 5))


def rate_limited(ip):
    now = time.time()
    hits = [t for t in _attempts.get(ip, []) if now - t < 3600]
    _attempts[ip] = hits
    return len(hits) >= RATE_LIMIT


def record_attempt(ip):
    _attempts.setdefault(ip, []).append(time.time())


def ra_create_account(username, password, email):
    """Returns (ok, message). Talks to the worldserver RA console."""
    repack_path = Path(CONFIG["repack_json"])
    if not repack_path.is_absolute():
        repack_path = HERE / repack_path
    repack = json.loads(repack_path.read_text(encoding="utf-8"))
    host = CONFIG.get("ra_host", "127.0.0.1")
    port = int(repack.get("raPort", 3443))
    with socket.create_connection((host, port), timeout=10) as sock:
        def read_until(markers, timeout=10):
            # Prompts have no trailing newline, so read raw chunks.
            sock.settimeout(timeout)
            buf = b""
            try:
                while not any(m in buf for m in markers):
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    buf += chunk
            except (socket.timeout, TimeoutError):
                pass
            return buf.decode("utf-8", "replace")

        print(f"RA greeting: {read_until([b'Username:'])!r}", file=sys.stderr)
        sock.sendall((repack["raUsername"] + "\r\n").encode())
        print(f"RA after user: {read_until([b'Password:'])!r}", file=sys.stderr)
        sock.sendall((repack["raPassword"] + "\r\n").encode())
        print(f"RA after pass: {read_until([b'AC>', b'>'], timeout=5)!r}", file=sys.stderr)
        cmd = f"account create {username} {password}"
        if email:
            cmd += f" {email}"
        sock.sendall((cmd + "\r\n").encode())
        text = read_until([b"AC>"], timeout=5)
        print(f"RA response: {text!r}", file=sys.stderr)
    low = text.lower()
    if "account created" in low:
        return True, "Account created. You can log in to the game now."
    if "already exist" in low:
        return False, "That username is already taken."
    if "invalid" in low or "usage" in low:
        return False, "The server rejected that username or password."
    return False, "The server did not confirm creation. Try again, or ask an admin."


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        origin = self.headers.get("Origin", "")
        allowed = CONFIG.get("allowed_origins", [])
        if origin in allowed:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        if self.path != "/register":
            return self._json(404, {"ok": False, "message": "Not found."})
        ip = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        if rate_limited(ip):
            return self._json(429, {"ok": False, "message": "Too many attempts. Try again later."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._json(400, {"ok": False, "message": "Bad request."})

        # Honeypot: real users never fill this hidden field.
        if data.get("website"):
            return self._json(200, {"ok": True, "message": "Account created."})

        invite = CONFIG.get("invite_code", "")
        if invite and data.get("invite") != invite:
            return self._json(403, {"ok": False, "message": "Invalid invite code."})

        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        email = str(data.get("email", "")).strip()
        if not USERNAME_RE.match(username):
            return self._json(400, {"ok": False, "message": "Username must be 3-16 letters, numbers or underscores."})
        if not PASSWORD_RE.match(password):
            return self._json(400, {"ok": False, "message": "Password must be 6-32 characters, no spaces."})
        if email and not EMAIL_RE.match(email):
            return self._json(400, {"ok": False, "message": "That email does not look valid."})

        record_attempt(ip)
        try:
            ok, message = ra_create_account(username, password, email)
        except Exception as exc:  # server down, RA unreachable, etc.
            print(f"RA error: {exc}", file=sys.stderr)
            return self._json(503, {"ok": False, "message": "Registration is unavailable right now (server offline?)."})
        return self._json(200 if ok else 400, {"ok": ok, "message": message})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.client_address[0], fmt % args))


if __name__ == "__main__":
    port = int(CONFIG.get("listen_port", 8765))
    print(f"Registration API on 127.0.0.1:{port} (expose via tunnel, not directly)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
