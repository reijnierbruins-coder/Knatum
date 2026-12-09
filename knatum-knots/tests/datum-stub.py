#!/usr/bin/env python3
"""DATUM fixture that models native HTTP Digest + per-process CSRF protection."""
from __future__ import annotations

import hashlib
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

REALM = "DATUM Gateway"
NONCE = "knatum-ci-datum-nonce"
USERNAME = "admin"
PASSWORD = "datum-ci-password"
CSRF_TOKEN = "knatum-ci-native-csrf-token"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def authorization_fields(header: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for match in re.finditer(r'([A-Za-z][A-Za-z0-9_-]*)=(?:"([^"]*)"|([^, ]+))', header):
        fields[match.group(1)] = match.group(2) if match.group(2) is not None else match.group(3)
    return fields


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status: int, content_type: str, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def authorized(self, path: str) -> bool:
        header = self.headers.get("Authorization", "")
        fields = authorization_fields(header) if header.startswith("Digest ") else {}
        uri = fields.get("uri", "")
        valid = (
            fields.get("username") == USERNAME
            and fields.get("realm") == REALM
            and fields.get("nonce") == NONCE
            and fields.get("qop") == "auth"
            and fields.get("algorithm", "SHA-256").upper() == "SHA-256"
            and uri == path
        )
        if valid:
            ha1 = digest(f"{USERNAME}:{REALM}:{PASSWORD}")
            ha2 = digest(f"{self.command}:{uri}")
            expected = digest(
                f"{ha1}:{NONCE}:{fields.get('nc', '')}:{fields.get('cnonce', '')}:auth:{ha2}"
            )
            valid = fields.get("response", "").lower() == expected
        return valid

    def challenge(self) -> None:
        challenge = f'Digest realm="{REALM}", nonce="{NONCE}", qop="auth", algorithm=SHA-256'
        self.send_body(401, "text/plain", b"This action requires admin access.", {"WWW-Authenticate": challenge})

    def require_csrf(self, fields: dict[str, list[str]]) -> bool:
        if fields.get("csrf") != [CSRF_TOKEN]:
            self.send_body(403, "text/html; charset=utf-8", b"DATUM native CSRF validation failed")
            return False
        return True

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path in {"/config", "/clients", "/threads", "/cmd"}:
            if not self.authorized(path):
                self.challenge()
                return
            if path == "/cmd":
                self.send_body(200, "application/json", b'{"authenticated":true}')
            elif path == "/config":
                page = (
                    "<!doctype html><html><head><title>DATUM Configuration</title>"
                    "<link rel='stylesheet' href='./assets/style.css'></head><body>"
                    "<form action='/config' method='post'>"
                    f"<input type='hidden' name='csrf' value='{CSRF_TOKEN}'>"
                    "<input name='mining_pool_address' value=''>"
                    "<button>Save</button></form></body></html>"
                ).encode()
                self.send_body(200, "text/html; charset=utf-8", page)
            else:
                self.send_body(200, "text/html; charset=utf-8", b"<!doctype html><html><body>DATUM_ADMIN_PAGE_TEST</body></html>")
            return

        if path == "/assets/style.css":
            self.send_body(200, "text/css; charset=utf-8", b"body { background-color: rgb(10, 20, 30); color: rgb(240, 240, 240); }")
            return
        if path == "/":
            page = b'<!doctype html><html><head><title>DATUM</title></head><body><a href="/config">Config</a><main>DATUM_PROXY_TEST</main></body></html>'
            self.send_body(200, "text/html; charset=utf-8", page)
            return
        self.send_body(200, "text/plain; charset=utf-8", b"DATUM test endpoint")

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        fields = parse_qs(body.decode("utf-8", errors="replace"), keep_blank_values=True)
        if path in {"/config", "/cmd"}:
            if not self.require_csrf(fields):
                return
            if not self.authorized(path):
                self.challenge()
                return
            if path == "/config":
                page = b"""<!doctype html><html><head>
<title>DATUM Gateway Configuration - Restarting</title>
<link rel='stylesheet' href='./assets/style.css'></head><body>
<h2>Changes Successful</h2>
<div>DATUM Gateway is restarting... Please wait a few seconds before continuing.</div>
<form action='/config' method='get' name='continue_form'><button>Continue</button></form>
<script>setTimeout(function(){document.continue_form.submit();},10000);</script>
</body></html>"""
                self.send_body(302, "text/html; charset=utf-8", page)
            else:
                self.send_body(302, "text/html; charset=utf-8", b"DATUM command accepted", {"Location": "/threads"})
            return
        self.do_GET()

    def log_message(self, format: str, *args: object) -> None:
        print("datum-stub:", format % args, flush=True)


ThreadingHTTPServer(("0.0.0.0", 80), Handler).serve_forever()
