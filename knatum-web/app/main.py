"""Knatum web gateway.

The browser handles public-key wallet derivation and PSBT assembly. The server
never accepts mnemonics, passphrases or private keys. It reads the installed Knots
RPC cookie from a read-only mount and performs descriptor-based UTXO scans.
"""
from __future__ import annotations

import asyncio
import html
import json
import logging
import os
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path
from decimal import Decimal
from typing import Any

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
import httpx
from websockets.exceptions import ConnectionClosed
from websockets.legacy.client import connect as websocket_connect
from pydantic import BaseModel, Field

STATIC = Path(__file__).resolve().parent / "static"
RPC_URL = os.environ.get("KNOTS_RPC_URL", "http://10.21.21.70:18447").rstrip("/")
RPC_COOKIE_FILE = os.environ.get("KNOTS_RPC_COOKIE_FILE", "/run/knots/.cookie")
RPC_USER = os.environ.get("KNOTS_RPC_USER", "")
RPC_PASS = os.environ.get("KNOTS_RPC_PASS", "")
RPC_TIMEOUT = float(os.environ.get("KNOTS_RPC_TIMEOUT", "15"))
KNOTS_DASHBOARD_URL = os.environ.get("KNOTS_DASHBOARD_URL", "http://10.21.21.70:3000").rstrip("/")
DATUM_DASHBOARD_URL = os.environ.get("DATUM_DASHBOARD_URL", "http://10.21.21.71:7152").rstrip("/")
DATUM_API_URL = os.environ.get("DATUM_API_URL", "http://10.21.21.71:7152/umbrel-api").rstrip("/")
DATUM_ADMIN_PASSWORD = os.environ.get("DATUM_ADMIN_PASSWORD", "")
DATUM_CONFIG_FILE = os.environ.get("DATUM_CONFIG_FILE", "/run/datum/datum_gateway_config.json")
logger = logging.getLogger("knatum.proxy")
app = FastAPI(title="Knatum", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/knatum-assets", StaticFiles(directory=STATIC), name="knatum-assets")


@app.get("/favicon.ico", include_in_schema=False)
def knatum_favicon():
    """Serve an SVG browser favicon containing the existing Knots pictogram."""
    return FileResponse(
        STATIC / "logos" / "knots-favicon.svg",
        media_type="image/svg+xml",
        headers={"Cache-Control": "no-cache, max-age=0, must-revalidate"},
    )
READ_METHODS = {"getblockchaininfo", "getnetworkinfo", "getmempoolinfo", "getblockcount", "getmininginfo", "getdescriptorinfo", "scantxoutset", "gettxout"}


def _origin_matches_host(origin: str, host: str, scheme_hint: str | None = None) -> bool:
    """Compare a browser Origin with a host authority, including default ports."""
    try:
        parsed_origin = urlsplit(origin)
        parsed_host = urlsplit("//" + host)
        if (
            parsed_origin.scheme.lower() not in {"http", "https"}
            or not parsed_origin.hostname
            or not parsed_host.hostname
            or parsed_origin.username is not None
            or parsed_origin.password is not None
            or parsed_origin.path not in ("", "/")
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            return False
        scheme = parsed_origin.scheme.lower()
        if scheme_hint and (scheme_hint not in {"http", "https"} or scheme != scheme_hint):
            return False
        origin_port = parsed_origin.port or (443 if scheme == "https" else 80)
        host_port = parsed_host.port or (443 if scheme == "https" else 80)
        return (
            parsed_origin.hostname.rstrip(".").lower()
            == parsed_host.hostname.rstrip(".").lower()
            and origin_port == host_port
        )
    except ValueError:
        return False


def same_origin(request: Request) -> None:
    """Validate browser Origin against the public host preserved by Umbrel.

    Umbrel's app proxy can replace Host with the internal app-container address.
    In that deployment, X-Forwarded-Host is the public authority the browser
    actually addressed. Accept it only with browser Fetch Metadata that is
    same-origin or same-site, and still reject every explicit cross-site POST.
    """
    origin = request.headers.get("origin", "").strip()
    host = request.headers.get("host", "").strip()
    fetch_site = request.headers.get("sec-fetch-site", "").strip().lower()
    forwarded_host = request.headers.get("x-forwarded-host", "").split(",", 1)[0].strip()
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip().lower()

    if fetch_site == "cross-site":
        raise HTTPException(status_code=403, detail="Same-origin request required")

    if origin and host and _origin_matches_host(origin, host):
        return

    # Host may be rewritten by Umbrel. In that case the Origin must match
    # the public authority forwarded by its app proxy; same-site alone is
    # never enough to authorize a mutation.
    if (
        origin
        and forwarded_host
        and fetch_site in {"same-origin", "same-site"}
        and _origin_matches_host(origin, forwarded_host, forwarded_proto or None)
    ):
        return

    # Retain the narrow same-origin fallback for Umbrel proxy versions that
    # rewrite Host but do not provide X-Forwarded-Host.
    if origin and fetch_site == "same-origin":
        return

    logger.warning(
        "Rejected state-changing request: path=%s host=%s origin=%s forwarded_host=%s "
        "forwarded_proto=%s fetch_site=%s",
        request.url.path, host, origin, forwarded_host, forwarded_proto, fetch_site,
    )
    raise HTTPException(status_code=403, detail="Same-origin request required")


def rpc(method: str, params: list[Any] | None = None, timeout: float | None = None) -> Any:
    if method not in READ_METHODS | {"finalizepsbt", "testmempoolaccept", "decoderawtransaction", "sendrawtransaction"}:
        raise HTTPException(status_code=404, detail="RPC method is not exposed")
    try:
        cookie = Path(RPC_COOKIE_FILE).read_text(encoding="utf-8").strip()
        if ":" not in cookie:
            raise ValueError("Malformed RPC cookie")
        auth = cookie.encode()
    except OSError:
        if RPC_USER and RPC_PASS:
            auth = f"{RPC_USER}:{RPC_PASS}".encode()
        else:
            raise HTTPException(status_code=503, detail="Knots RPC authentication is not configured") from None
    import base64
    payload = json.dumps({"jsonrpc": "1.0", "id": "knatum", "method": method, "params": params or []}).encode()
    request = urllib.request.Request(
        RPC_URL, data=payload,
        headers={"Authorization": "Basic " + base64.b64encode(auth).decode("ascii"),
                 "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout or RPC_TIMEOUT) as response:
            data = json.loads(response.read(4_000_000))
    except urllib.error.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Knots RPC returned HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="Could not reach Knots RPC") from None
    if data.get("error"):
        message = data["error"].get("message", "RPC error")
        raise HTTPException(status_code=502, detail=f"Knots RPC error: {message[:160]}")
    return data.get("result")


class WalletScan(BaseModel):
    account_xpub: str = Field(min_length=100, max_length=120)
    fingerprint: str = Field(pattern=r"^[0-9a-fA-F]{8}$")
    range_end: int = Field(default=999, ge=74, le=5000)


class FinalizeRequest(BaseModel):
    psbt: str = Field(min_length=20, max_length=2_000_000)


class BroadcastRequest(BaseModel):
    raw_tx_hex: str = Field(min_length=20, max_length=8_000_000, pattern=r"^(?:[0-9a-fA-F]{2})+$")
    txid: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-fA-F]{64}$")
    confirmed: bool = False


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith("/wallet"):
        return response
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
        "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    return response



def current_datum_admin_password() -> str:
    """Read the actual persisted DATUM password; use APP_PASSWORD only as a safe fallback."""
    try:
        config = json.loads(Path(DATUM_CONFIG_FILE).read_text(encoding="utf-8"))
        password = config.get("api", {}).get("admin_password")
        if isinstance(password, str) and password and password != "umbrel":
            return password
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return DATUM_ADMIN_PASSWORD


def rewrite_datum_root_paths(content: str, prefix: str) -> str:
    """Keep DATUM navigation, stylesheets and assets inside its reverse-proxy namespace."""
    if not prefix:
        return content

    # DATUM's Status/Home control points to the upstream root. In Knatum that
    # root belongs to Knots, so rewrite exact root-only URLs to DATUM's root.
    content = re.sub(
        r'(?P<lead>["\'\x60(=])/(?P<quote>["\'\x60])',
        lambda match: match.group("lead") + prefix + "/" + match.group("quote"),
        content,
    )

    # Some DATUM admin templates use relative asset paths. Because /config,
    # /clients and /threads must stay at the origin root for HTTP Digest, those
    # relative URLs would otherwise resolve against Knots (and lose DATUM CSS).
    relative_asset = re.compile(
        r'(?P<attr>\b(?:href|src)\s*=\s*)(?P<quote>["\'\x60])'
        r'(?!/|#|[a-z][a-z0-9+.-]*:)(?P<path>(?:\./)?(?:assets|static|css|js|fonts|images)/[^"\'\x60]+)(?P=quote)',
        re.IGNORECASE,
    )
    content = relative_asset.sub(
        lambda match: match.group("attr") + match.group("quote")
        + prefix + "/" + match.group("path").removeprefix("./") + match.group("quote"),
        content,
    )

    # Rewrite remaining root-relative paths, but preserve routes whose exact
    # URI is part of DATUM's Digest authentication contract.
    pattern = re.compile(
        r"""(?P<lead>["'\x60(=])/(?!(?:/|datum(?:/|["'?#])|knatum-assets(?:/|["'?#])|wallet(?:/|["'?#])|config(?:/|["'?#])|clients(?:/|["'?#])|threads(?:/|["'?#])|cmd(?:/|["'?#])|knatum-api(?:/|["'?#])))(?P<path>[A-Za-z0-9._~!$&()*+,;=:@%/?#-]+)"""
    )
    return pattern.sub(lambda match: match.group("lead") + prefix + "/" + match.group("path"), content)


def rewrite_datum_config_label(content: str) -> str:
    """Put the rented-rig explanation on its own line in DATUM's config form."""
    original = (
        "Serve miners below the pool's minimum difficulty "
        "(work stays committed at the minimum; recommended for rented rigs)"
    )
    replacement = (
        "Serve miners below the pool's minimum difficulty"
        "<br>(work stays committed at the minimum; recommended for rented rigs)"
    )
    return content.replace(original, replacement)


def rewrite_datum_config_style(content: str) -> str:
    """Keep editable DATUM fields dark, including focused and browser-autofilled inputs."""
    style = (
        '<style id="knatum-datum-input-theme">'
        'input:not([type="checkbox"]),select{color:#fff!important;background-color:#050505!important;'
        'caret-color:#fff!important;color-scheme:dark}'
        'input:not([type="checkbox"]):focus,select:focus{color:#fff!important;'
        'background-color:#111!important;outline-color:#a65d0d}'
        'input:-webkit-autofill,input:-webkit-autofill:hover,input:-webkit-autofill:focus{'
        '-webkit-text-fill-color:#fff!important;-webkit-box-shadow:0 0 0 1000px #050505 inset!important;'
        'caret-color:#fff!important}'
        '</style>'
    )
    if 'id="knatum-datum-input-theme"' in content:
        return content
    match = re.search(r"</head\s*>", content, re.IGNORECASE)
    if match:
        return content[:match.start()] + style + content[match.start():]
    return style + content


def inject_knatum_favicon(content: str) -> str:
    """Replace upstream Knots favicon declarations with Knatum's own pictogram."""
    content = re.sub(
        r"""<link\b(?=[^>]*\brel\s*=\s*["'](?:shortcut\s+)?icon["'])[^>]*>""",
        "",
        content,
        flags=re.IGNORECASE,
    )
    link = '<link rel="icon" type="image/svg+xml" href="/knatum-assets/logos/knots-favicon.svg?v=0.1.29">'
    head = re.search(r"</head\s*>", content, re.IGNORECASE)
    if head:
        return content[:head.start()] + link + content[head.start():]
    return link + content


async def reverse_proxy(request: Request, upstream_base: str, prefix: str, path: str = "") -> Response:
    target = upstream_base + ("/" + path if path else "/")
    if request.url.query:
        target += "?" + request.url.query
    excluded = {"host", "content-length", "connection", "transfer-encoding"}
    headers = {k: v for k, v in request.headers.items() if k.lower() not in excluded}
    headers["X-Forwarded-Prefix"] = prefix
    headers["X-Forwarded-Host"] = request.headers.get("host", "")
    headers["X-Forwarded-Proto"] = request.url.scheme
    headers["Origin"] = upstream_base
    headers["Referer"] = upstream_base + "/"
    try:
        async with httpx.AsyncClient(timeout=60, follow_redirects=False) as client:
            upstream = await client.request(request.method, target, headers=headers, content=await request.body())
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Dashboard service is not available") from None
    content = upstream.content
    content_type = upstream.headers.get("content-type", "").lower()
    should_rewrite_text = any(t in content_type for t in ("text/html", "text/css", "javascript", "application/json", "manifest"))
    try:
        decoded = content.decode("utf-8") if should_rewrite_text or request.url.path == "/" else ""
        # Preserve upstream dashboard HTML; its dock is built into the React app.
        is_html = "text/html" in content_type or (
            request.url.path == "/" and bool(re.match(r"\s*(?:<!doctype\s+html|<html\b)", decoded, re.IGNORECASE))
        )
        if should_rewrite_text and decoded:
            for root in ("/api/", "/assets/", "/static/", "/favicon", "/manifest", "/_next/"):
                decoded = decoded.replace('"' + root, '"' + prefix + root)
                decoded = decoded.replace("'" + root, "'" + prefix + root)
                decoded = decoded.replace('href="' + root, 'href="' + prefix + root)
                decoded = decoded.replace('src="' + root, 'src="' + prefix + root)
                decoded = decoded.replace("url(" + root, "url(" + prefix + root)
        # The root route intentionally displays the upstream Knots UI. Override
        # its upstream favicon too; editing only /wallet leaves the active tab unchanged.
        if prefix == "" and request.url.path == "/" and is_html and decoded:
            decoded = inject_knatum_favicon(decoded)
        if prefix == "/datum" and should_rewrite_text and decoded:
            decoded = rewrite_datum_root_paths(decoded, prefix)
            if request.url.path == "/config" and "text/html" in content_type:
                decoded = rewrite_datum_config_label(decoded)
                decoded = rewrite_datum_config_style(decoded)
        if decoded and (should_rewrite_text or is_html):
            content = decoded.encode("utf-8")
    except UnicodeDecodeError:
        pass
    response_headers = {}
    blocked = {"content-length", "content-encoding", "transfer-encoding", "connection", "keep-alive", "server", "date", "x-frame-options"}
    for key, value in upstream.headers.items():
        if key.lower() not in blocked and key.lower() != "location" and key.lower() != "set-cookie":
            response_headers[key] = value
    csp = response_headers.get("content-security-policy")
    if csp:
        response_headers["content-security-policy"] = re.sub(
            r"frame-ancestors\s+[^;]+", "frame-ancestors 'self'", csp, flags=re.IGNORECASE
        )
    # Share DATUM's Digest protection space across its admin pages on this origin.
    # The Digest response remains bound to the exact URI and is verified upstream.
    digest_challenge = response_headers.get("www-authenticate")
    if upstream.status_code == 401 and digest_challenge and digest_challenge.lower().startswith("digest "):
        if "domain=" not in digest_challenge.lower():
            response_headers["www-authenticate"] = digest_challenge + ', domain="/"'

    location = upstream.headers.get("location")
    if location:
        if location.startswith("/") and prefix and not location.startswith(prefix + "/") and not location.startswith(("/config", "/clients", "/threads", "/cmd")):
            location = prefix + location
        elif location.startswith(upstream_base):
            location = prefix + location[len(upstream_base):]
        response_headers["location"] = location
    cookie = upstream.headers.get("set-cookie")
    if cookie:
        response_headers["set-cookie"] = cookie.replace("Path=/;", "Path=" + prefix + "/;")
    return Response(content, status_code=upstream.status_code, headers=response_headers)


async def websocket_proxy(websocket: WebSocket, upstream_base: str, upstream_path: str | None = None) -> None:
    """Bridge a browser WebSocket to the dashboard without terminating its stream."""
    target = upstream_base.replace("http://", "ws://", 1).replace("https://", "wss://", 1)
    target += upstream_path if upstream_path is not None else websocket.url.path
    if websocket.url.query:
        target += "?" + websocket.url.query

    excluded = {"host", "connection", "upgrade", "sec-websocket-key",
                "sec-websocket-version", "sec-websocket-extensions",
                "sec-websocket-protocol", "content-length", "origin"}
    headers = [(key, value) for key, value in websocket.headers.items()
               if key.lower() not in excluded]
    headers.extend([
        ("Origin", upstream_base),
        ("X-Forwarded-Host", websocket.headers.get("host", "")),
        ("X-Forwarded-Proto", websocket.url.scheme),
    ])
    protocols = websocket.headers.get("sec-websocket-protocol", "")
    subprotocols = [item.strip() for item in protocols.split(",") if item.strip()]
    upstream = None
    try:
        upstream = await websocket_connect(
            target,
            extra_headers=headers,
            subprotocols=subprotocols or None,
            origin=upstream_base,
            open_timeout=10,
            close_timeout=2,
            ping_interval=None,
            max_size=None,
        )
        accept_args = {"subprotocol": upstream.subprotocol} if upstream.subprotocol else {}
        await websocket.accept(**accept_args)

        async def browser_to_dashboard():
            while True:
                message = await websocket.receive()
                if message["type"] == "websocket.disconnect":
                    return
                if message.get("text") is not None:
                    await upstream.send(message["text"])
                elif message.get("bytes") is not None:
                    await upstream.send(message["bytes"])

        async def dashboard_to_browser():
            async for message in upstream:
                if isinstance(message, str):
                    await websocket.send_text(message)
                else:
                    await websocket.send_bytes(message)

        tasks = {
            asyncio.create_task(browser_to_dashboard()),
            asyncio.create_task(dashboard_to_browser()),
        }
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        for task in done:
            if task.cancelled():
                continue
            error = task.exception()
            if error and not isinstance(error, (WebSocketDisconnect, ConnectionClosed)):
                raise error
    except (WebSocketDisconnect, ConnectionClosed):
        pass
    except Exception:
        logger.exception("Dashboard WebSocket proxy failed for %s", websocket.url.path)
        if websocket.client_state.name == "CONNECTED":
            await websocket.close(code=1011, reason="Dashboard WebSocket unavailable")
    finally:
        if upstream is not None:
            await upstream.close()


@app.websocket("/datum/{path:path}")
async def datum_dashboard_websocket(path: str, websocket: WebSocket):
    await websocket_proxy(websocket, DATUM_DASHBOARD_URL, "/" + path)


@app.websocket("/{path:path}")
async def knots_dashboard_websocket(path: str, websocket: WebSocket):
    # The browser dashboard uses same-origin WebSockets for live node state.
    await websocket_proxy(websocket, KNOTS_DASHBOARD_URL)


@app.api_route("/datum", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_root(request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return RedirectResponse("/datum/", status_code=307)



@app.get("/datum/open", response_class=HTMLResponse)
async def datum_open():
    """Show copyable DATUM admin credentials before entering its unauthenticated status dashboard."""
    admin_password = current_datum_admin_password()
    if not admin_password:
        return HTMLResponse(
            "<!doctype html><title>DATUM credentials unavailable</title>"
            "<h1>DATUM admin credentials unavailable</h1>"
            "<p>Umbrel did not provide the generated app password. Check the Knatum app environment.</p>",
            status_code=503,
            headers={"Cache-Control": "no-store, max-age=0", "Pragma": "no-cache"},
        )
    password = html.escape(admin_password)
    page = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Knettermans Datum — Admin credentials</title>'
        '<style>:root{color-scheme:dark}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b0e13;color:#edf2f7;font:16px/1.5 system-ui,sans-serif}'
        'main{width:min(560px,calc(100% - 40px));padding:28px;background:#151b24;border:1px solid #2b3543;border-radius:16px}'
        'p{color:#aab6c5}.credential{display:grid;gap:6px;margin:18px 0}code{display:block;padding:13px;background:#0b1017;border:1px solid #344153;border-radius:8px;overflow-wrap:anywhere;user-select:all;color:#fff}'
        'a{display:inline-block;margin-top:12px;padding:11px 16px;border-radius:8px;background:#a65d0d;color:white;text-decoration:none;font-weight:650}</style>'
        '</head><body><main><h1>Knettermans Datum</h1>'
        '<p>Copy these administrator credentials. The dashboard opens without a login; Datum asks for them only when you open Configuration.</p>'
        '<div class="credential"><strong>Username</strong><code>admin</code></div>'
        '<div class="credential"><strong>Password</strong><code>' + password + '</code></div>'
        '<p>Keep this page available so you can copy the password when Configuration asks for it.</p>'
        '<a href="/datum/">Continue to Datum</a></main></body></html>'
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store, max-age=0", "Pragma": "no-cache"})


def is_datum_restart_response(response: Response) -> bool:
    """Recognise DATUM's native successful restart page, never its 302 error page."""
    if response.status_code != 302:
        return False
    if "text/html" not in response.headers.get("content-type", "").lower():
        return False
    body = getattr(response, "body", b"")
    if not body:
        return False
    page = body.decode("utf-8", errors="replace")
    return bool(
        re.search(
            r"<title>\s*DATUM Gateway Configuration\s*-\s*Restarting\s*</title>",
            page,
            re.IGNORECASE,
        )
        and re.search(r"<h2>\s*Changes Successful\s*</h2>", page, re.IGNORECASE)
    )


def datum_restart_wait_response() -> HTMLResponse:
    """Keep the user in the embedded dashboard until DATUM's own restart finishes."""
    page = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="referrer" content="same-origin">
  <title>DATUM configuration saved</title>
  <style>
    :root{color-scheme:dark}*{box-sizing:border-box}
    body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;
      background:#0b0e13;color:#edf2f7;font:16px/1.5 system-ui,sans-serif}
    main{width:min(560px,100%);padding:28px;background:#151b24;
      border:1px solid #2b3543;border-radius:16px}
    p{color:#aab6c5}#state{color:#f0b35d;font-weight:650}
    button{margin-top:12px;padding:11px 16px;border:0;border-radius:8px;
      background:#a65d0d;color:white;font-weight:650;cursor:pointer}
    a{color:#f0b35d}
  </style>
</head>
<body>
  <main>
    <h1>DATUM configuration saved</h1>
    <p>DATUM is restarting its gateway to apply your changes. Knots and the rest of Knatum are left running.</p>
    <p id="state" role="status" aria-live="polite">Waiting for DATUM to come back online…</p>
    <p id="detail">This page will return to the DATUM dashboard automatically.</p>
    <button id="retry" type="button" hidden>Check again</button>
    <p><a href="/datum/">Open DATUM dashboard manually</a></p>
  </main>
  <script>
    (() => {
      const state = document.getElementById("state");
      const detail = document.getElementById("detail");
      const retry = document.getElementById("retry");
      const started = Date.now();
      let timer = null;
      let checking = false;
      async function check() {
        if (checking) return;
        checking = true;
        retry.hidden = true;
        state.textContent = "Checking DATUM…";
        try {
          const response = await fetch("/datum/", {
            method: "GET",
            cache: "no-store",
            credentials: "same-origin",
            headers: {"X-Knatum-Datum-Recovery": "1"}
          });
          const type = response.headers.get("content-type") || "";
          if (response.ok && type.includes("text/html")) {
            const markup = await response.text();
            const normalized = markup.toLowerCase();
            if ((normalized.includes("<html") || normalized.includes("<!doctype html")) && normalized.includes("datum")) {
              state.textContent = "DATUM is back online. Returning to its dashboard…";
              detail.textContent = "Your saved configuration is now active.";
              window.location.replace("/datum/");
              return;
            }
          }
        } catch (_) {
          // A short 502/connection refusal is expected while DATUM re-execs.
        } finally {
          checking = false;
        }
        if (Date.now() - started >= 120000) {
          state.textContent = "DATUM has not responded yet.";
          detail.textContent = "The save page is still safe to leave. You can retry or open the dashboard manually.";
          retry.hidden = false;
          return;
        }
        state.textContent = "DATUM is restarting. Checking again in a moment…";
        timer = window.setTimeout(check, 2000);
      }
      retry.addEventListener("click", () => {
        if (timer) window.clearTimeout(timer);
        check();
      });
      // Give DATUM time to quiesce its HTTP listener before the first probe.
      timer = window.setTimeout(check, 5000);
    })();
  </script>
</body>
</html>"""
    return HTMLResponse(
        page,
        status_code=200,
        headers={
            "Cache-Control": "no-store, max-age=0",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
        },
    )


@app.api_route("/config", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_config_auth_route(request: Request):
    """Preserve DATUM's protected /config URI and recover from its native restart page."""
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    response = await reverse_proxy(request, DATUM_DASHBOARD_URL, "/datum", "config")
    if request.method == "POST" and is_datum_restart_response(response):
        return datum_restart_wait_response()
    return response


@app.api_route("/clients", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_clients_auth_route(request: Request):
    """Preserve DATUM's protected /clients URI for its native Digest authentication."""
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return await reverse_proxy(request, DATUM_DASHBOARD_URL, "/datum", "clients")


@app.api_route("/threads", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_threads_auth_route(request: Request):
    """Preserve DATUM's protected /threads URI for native Digest authentication."""
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return await reverse_proxy(request, DATUM_DASHBOARD_URL, "/datum", "threads")


@app.api_route("/cmd", methods=["POST", "PUT", "PATCH", "OPTIONS"])
async def datum_command_auth_route(request: Request):
    """Preserve DATUM's protected command endpoint and Digest URI."""
    if request.method != "OPTIONS":
        same_origin(request)
    return await reverse_proxy(request, DATUM_DASHBOARD_URL, "/datum", "cmd")


@app.api_route("/datum/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_proxy(path: str, request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return await reverse_proxy(request, DATUM_DASHBOARD_URL, "/datum", path)


@app.get("/")
async def knots_home(request: Request):
    return await reverse_proxy(request, KNOTS_DASHBOARD_URL, "")


@app.get("/wallet")
@app.get("/wallet/")
def wallet_workspace():
    return FileResponse(STATIC / "index.html")


@app.get("/signer")
def signer_workspace():
    return RedirectResponse("/wallet#signer", status_code=307)


@app.get("/knatum-api/health")
def health():
    return {"status": "ok", "rpc_auth_configured": Path(RPC_COOKIE_FILE).is_file() or bool(RPC_USER and RPC_PASS)}


@app.get("/knatum-api/node/status")
def node_status():
    # Keep dashboard checks short; optional metrics must not block node reachability.
    chain = rpc("getblockchaininfo", timeout=5)
    try:
        network = rpc("getnetworkinfo", timeout=3)
    except HTTPException:
        network = {}
    try:
        mempool = rpc("getmempoolinfo", timeout=3)
    except HTTPException:
        mempool = {}
    return {"chain": chain, "network": {"connections": network.get("connections"), "subversion": network.get("subversion")},
            "mempool": {"size": mempool.get("size"), "bytes": mempool.get("bytes")}}

def datum_configuration_state() -> dict[str, Any]:
    """Return non-secret readiness facts from the persisted DATUM configuration."""
    try:
        config = json.loads(Path(DATUM_CONFIG_FILE).read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("DATUM config must be an object")
    except (OSError, ValueError, TypeError):
        return {"configured": False, "mode": "unknown", "missing": ["DATUM configuration file"]}

    bitcoind = config.get("bitcoind") if isinstance(config.get("bitcoind"), dict) else {}
    mining = config.get("mining") if isinstance(config.get("mining"), dict) else {}
    datum = config.get("datum") if isinstance(config.get("datum"), dict) else {}
    payout_address = mining.get("pool_address")
    rpc_fields = ("rpcurl", "rpcuser", "rpcpassword")
    rpc_configured = all(
        isinstance(bitcoind.get(key), str)
        and bool(bitcoind.get(key).strip())
        and "auto-configure-on-install" not in bitcoind.get(key, "")
        for key in rpc_fields
    )
    pooled_only = bool(datum.get("pooled_mining_only", False))
    pool_host = datum.get("pool_host") if isinstance(datum.get("pool_host"), str) else ""
    missing = []
    if not isinstance(payout_address, str) or not payout_address.strip():
        missing.append("Bitcoin payout address")
    if not rpc_configured:
        missing.append("Knots RPC configuration")
    if pooled_only and not pool_host.strip():
        missing.append("DATUM pool host")
    return {
        "configured": not missing,
        "mode": "pooled" if pool_host.strip() or pooled_only else "solo",
        "missing": missing,
    }


@app.get("/knatum-api/datum/status")
async def datum_status():
    """Report DATUM API reachability, saved configuration and fresh block-template availability."""
    configuration = datum_configuration_state()
    try:
        async with httpx.AsyncClient(timeout=5, follow_redirects=False) as client:
            response = await client.get(DATUM_API_URL)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                raise ValueError("Unexpected DATUM widget response")

            stats = {}
            for item in payload["items"]:
                if isinstance(item, dict) and item.get("title"):
                    stats[str(item["title"])] = {
                        "text": str(item.get("text", "")),
                        "subtext": str(item.get("subtext", "")),
                    }

            job = None
            node_connected = False
            api_root = DATUM_API_URL.rsplit("/", 1)[0]
            try:
                job_response = await client.get(api_root + "/v1/current_stratum_job")
                if job_response.status_code == 200:
                    candidate = job_response.json()
                    if isinstance(candidate, dict) and not candidate.get("error"):
                        block_value = candidate.get("block_value")
                        height = candidate.get("block_height")
                        job = {
                            "height": height,
                            "reward_xbt": (Decimal(str(block_value)) / Decimal(100_000_000)).quantize(Decimal("0.00000001"))
                                if block_value is not None else None,
                            "transactions": candidate.get("tx_count"),
                        }
                        node_connected = height is not None
            except (httpx.HTTPError, ValueError, TypeError):
                pass

        ready = bool(configuration["configured"] and node_connected)
        state = "ready" if ready else (
            "configuration_required" if not configuration["configured"] else "waiting_for_node_template"
        )
        return {
            "online": True,
            "configured": configuration["configured"],
            "missing": configuration["missing"],
            "mode": configuration["mode"],
            "node_connected": node_connected,
            "ready": ready,
            "status": state,
            "stats": stats,
            "job": job,
        }
    except (httpx.HTTPError, ValueError, TypeError):
        return {
            "online": False, "configured": configuration["configured"],
            "missing": configuration["missing"], "mode": configuration["mode"],
            "node_connected": False, "ready": False, "status": "offline",
            "stats": {}, "job": None, "error": "DATUM Gateway API is not reachable",
        }


@app.post("/knatum-api/wallet/scan")
def scan_wallet_rpc(body: WalletScan, request: Request):
    same_origin(request)
    xpub = body.account_xpub.strip()
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    if not xpub.startswith("xpub") or any(char not in alphabet for char in xpub):
        raise HTTPException(status_code=400, detail="Enter a valid mainnet account xpub; private keys are not accepted.")
    fingerprint = body.fingerprint.lower()
    descriptors = []
    for branch in (0, 1):
        raw_descriptor = f"wpkh([{fingerprint}/84h/0h/0h]{xpub}/{branch}/*)"
        info = rpc("getdescriptorinfo", [raw_descriptor])
        descriptors.append({"desc": info["descriptor"], "range": [0, body.range_end]})
    scan = rpc("scantxoutset", ["start", descriptors], timeout=900)
    if not scan or not scan.get("success"):
        raise HTTPException(status_code=502, detail="Knots could not complete the wallet UTXO scan.")
    unspents = []
    for item in scan.get("unspents", []):
        match = re.search(r"/([01])/(\d+)\)?(?:#|$)", item.get("desc", ""))
        if not match:
            continue
        txid, vout = item.get("txid"), int(item.get("vout", -1))
        if not txid or vout < 0:
            continue
        current = rpc("gettxout", [txid, vout, True])
        if not current:
            continue
        value_sats = int(Decimal(str(item["amount"])) * Decimal(100_000_000))
        unspents.append({
            "txid": txid, "vout": vout, "branch": int(match.group(1)),
            "index": int(match.group(2)), "value_sats": value_sats,
            "height": int(item.get("height", 0)),
            "confirmations": int(current.get("confirmations", 0)),
            "coinbase": bool(current.get("coinbase", False)),
            "script_pub_key": current.get("scriptPubKey", {}).get("hex", ""),
        })
    return {
        "height": int(scan.get("height", 0)),
        "bestblock": scan.get("bestblock"),
        "range_end": body.range_end,
        "unspents": unspents,
        "history_available": False,
    }


@app.post("/knatum-api/node/finalize")
def finalize_psbt(body: FinalizeRequest, request: Request):
    same_origin(request)
    result = rpc("finalizepsbt", [body.psbt, True])
    if not result or not result.get("complete") or not result.get("hex"):
        raise HTTPException(status_code=400, detail="Knots could not finalize every PSBT input")
    raw_hex = result["hex"]
    tx = rpc("decoderawtransaction", [raw_hex])
    checks = rpc("testmempoolaccept", [[raw_hex]])
    check = checks[0] if checks else {}
    return {"raw_tx_hex": raw_hex, "txid": tx.get("txid"), "vsize": tx.get("vsize"),
            "allowed": bool(check.get("allowed")), "reject_reason": check.get("reject-reason"),
            "fee_btc": (check.get("fees") or {}).get("base")}


@app.post("/knatum-api/node/broadcast")
def broadcast_tx(body: BroadcastRequest, request: Request):
    same_origin(request)
    if not body.confirmed:
        raise HTTPException(status_code=400, detail="Explicit broadcast confirmation is required")
    tx = rpc("decoderawtransaction", [body.raw_tx_hex.lower()])
    if tx.get("txid", "").lower() != body.txid.lower():
        raise HTTPException(status_code=400, detail="Transaction ID does not match the reviewed transaction")
    accepted = rpc("sendrawtransaction", [body.raw_tx_hex.lower()])
    if accepted.lower() != body.txid.lower():
        raise HTTPException(status_code=502, detail="Knots returned a different transaction ID")
    return {"txid": accepted}

@app.api_route("/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def knots_dashboard_proxy(path: str, request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return await reverse_proxy(request, KNOTS_DASHBOARD_URL, "", path)


