#!/usr/bin/env python3
"""Small DATUM fixture with the same HTTP Digest challenge used by the browser flow."""
from __future__ import annotations

import hashlib
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

REALM = "DATUM Gateway"
NONCE = "knatum-ci-datum-nonce"
USERNAME = "admin"
PASSWORD = "datum-ci-password"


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

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path in {"/config", "/clients", "/threads", "/cmd"}:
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
            if not valid:
                challenge = f'Digest realm="{REALM}", nonce="{NONCE}", qop="auth", algorithm=SHA-256'
                self.send_body(401, "text/plain", b"This action requires admin access.", {"WWW-Authenticate": challenge})
                return
            if path == "/cmd":
                self.send_body(200, "application/json", b'{"authenticated":true}')
            elif path == "/config":
                self.send_body(200, "text/html; charset=utf-8", b"<!doctype html><html><head><link rel='stylesheet' href='./assets/style.css'><style>input:not([type=checkbox]){color:white;background-color:black}</style></head><body><div class='container'><div class='header'><h1>DATUM</h1></div><div class='menu-container'><a href='/'>Status</a><a href='/config'>Config</a><a href='/clients'>Clients</a><a href='/threads'>Threads</a><a href='/coinbaser'>Coinbaser</a></div></div><div class='tables-container'><div class='table-wrapper'><div class='table-container'><main>DATUM_CONFIG_TEST</main><div class='flex-row'><label for='mining_pool_address' class='label'>Bitcoin Address:</label><input maxlength='100' name='mining_pool_address' id='mining_pool_address' value=''></div><div class='flex-row'><input type='checkbox' id='stratum_vardiff_below_pool_min'><label for='stratum_vardiff_below_pool_min' class='label' style='flex:1'>Serve miners below the pool's minimum difficulty (work stays committed at the minimum; recommended for rented rigs)</label></div></div></div></div></body></html>")
            else:
                self.send_body(200, "text/html; charset=utf-8", b"<!doctype html><html><head><link rel='stylesheet' href='./assets/style.css'></head><body><div class='container'><div class='header'><h1>DATUM</h1></div><div class='menu-container'><a href='/'>Status</a><a href='/config'>Config</a><a href='/clients'>Clients</a><a href='/threads'>Threads</a><a href='/coinbaser'>Coinbaser</a></div></div><div class='tables-container'><div class='table-wrapper'><div class='table-container'><main>DATUM_ADMIN_PAGE_TEST</main></div></div></div></body></html>")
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
        self.do_GET()

    def log_message(self, format: str, *args: object) -> None:
        print("datum-stub:", format % args, flush=True)


ThreadingHTTPServer(("0.0.0.0", 80), Handler).serve_forever()
