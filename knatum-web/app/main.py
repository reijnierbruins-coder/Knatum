"""Knatum web gateway.

The browser handles public-key wallet derivation and PSBT assembly. The server
never accepts mnemonics, passphrases or private keys. It reads the Knots RPC
cookie from a read-only mount and provides a constrained Electrum read client.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import re
import socket
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
import httpx
from pydantic import BaseModel, Field

STATIC = Path(__file__).resolve().parent / "static"
RPC_URL = os.environ.get("KNOTS_RPC_URL", "http://10.21.21.70:18447").rstrip("/")
RPC_COOKIE_FILE = os.environ.get("KNOTS_RPC_COOKIE_FILE", "/run/knots/.cookie")
RPC_TIMEOUT = float(os.environ.get("KNOTS_RPC_TIMEOUT", "15"))
KNOTS_DASHBOARD_URL = os.environ.get("KNOTS_DASHBOARD_URL", "http://10.21.21.70:3000").rstrip("/")
DATUM_DASHBOARD_URL = os.environ.get("DATUM_DASHBOARD_URL", "http://10.21.21.71:7152").rstrip("/")
ALLOWED_ELECTRUM_NETWORKS = tuple(ipaddress.ip_network(value) for value in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "127.0.0.0/8", "169.254.0.0/16", "100.64.0.0/10",
    "::1/128", "fc00::/7", "fe80::/10",
))

app = FastAPI(title="Knatum", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/assets", StaticFiles(directory=STATIC), name="assets")
READ_METHODS = {"getblockchaininfo", "getnetworkinfo", "getmempoolinfo", "getblockcount", "getmininginfo"}


def same_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    host = request.headers.get("host", "")
    if not origin or origin not in (f"http://{host}", f"https://{host}"):
        raise HTTPException(status_code=403, detail="Same-origin request required")


def rpc(method: str, params: list[Any] | None = None) -> Any:
    if method not in READ_METHODS | {"finalizepsbt", "testmempoolaccept", "decoderawtransaction", "sendrawtransaction"}:
        raise HTTPException(status_code=404, detail="RPC method is not exposed")
    try:
        cookie = Path(RPC_COOKIE_FILE).read_text(encoding="utf-8").strip()
        if ":" not in cookie:
            raise ValueError("Malformed RPC cookie")
        auth = cookie.encode()
    except OSError:
        raise HTTPException(status_code=503, detail="Knots RPC cookie is not available") from None
    import base64
    payload = json.dumps({"jsonrpc": "1.0", "id": "knatum", "method": method, "params": params or []}).encode()
    request = urllib.request.Request(
        RPC_URL, data=payload,
        headers={"Authorization": "Basic " + base64.b64encode(auth).decode("ascii"),
                 "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=RPC_TIMEOUT) as response:
            data = json.loads(response.read(4_000_000))
    except urllib.error.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Knots RPC returned HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="Could not reach Knots RPC") from None
    if data.get("error"):
        message = data["error"].get("message", "RPC error")
        raise HTTPException(status_code=502, detail=f"Knots RPC error: {message[:160]}")
    return data.get("result")


class ElectrumScan(BaseModel):
    host: str = Field(min_length=1, max_length=253)
    port: int = Field(ge=1, le=65535)
    tls: bool = False
    script_hashes: list[str] = Field(min_length=1, max_length=500)


class FinalizeRequest(BaseModel):
    psbt: str = Field(min_length=20, max_length=2_000_000)


class BroadcastRequest(BaseModel):
    raw_tx_hex: str = Field(min_length=20, max_length=8_000_000, pattern=r"^(?:[0-9a-fA-F]{2})+$")
    txid: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-fA-F]{64}$")
    confirmed: bool = False


def _allowed_ip(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return any(ip.version == network.version and ip in network for network in ALLOWED_ELECTRUM_NETWORKS)


async def validate_electrum_host(host: str, port: int) -> list[str]:
    try:
        literal = ipaddress.ip_address(host)
        addresses = [str(literal)]
    except ValueError:
        try:
            records = await asyncio.to_thread(socket.getaddrinfo, host, port, type=socket.SOCK_STREAM)
            addresses = sorted({record[4][0] for record in records})
        except OSError:
            raise HTTPException(status_code=400, detail="Electrum host could not be resolved") from None
    if not addresses or any(not _allowed_ip(item) for item in addresses):
        raise HTTPException(status_code=400, detail="Electrum connections are restricted to private/LAN or Tailscale addresses")
    return addresses


async def electrum_scan(body: ElectrumScan) -> dict[str, Any]:
    for value in body.script_hashes:
        if len(value) != 64 or any(c not in "0123456789abcdefABCDEF" for c in value):
            raise HTTPException(status_code=400, detail="Invalid Electrum script hash")
    addresses = await validate_electrum_host(body.host, body.port)
    connect_host = addresses[0]
    tls_context = ssl.create_default_context() if body.tls else None
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(connect_host, body.port, ssl=tls_context, server_hostname=body.host if body.tls else None),
            timeout=10,
        )
    except Exception:
        raise HTTPException(status_code=502, detail="Could not connect to the configured Electrum server") from None

    next_id = 1
    pending: dict[int, tuple[str, str]] = {}
    responses: dict[int, Any] = {}

    async def send(method: str, params: list[Any], key: str, subkey: str) -> None:
        nonlocal next_id
        ident = next_id
        next_id += 1
        pending[ident] = (key, subkey)
        writer.write((json.dumps({"jsonrpc": "2.0", "id": ident, "method": method, "params": params}) + "\n").encode())
    
    try:
        await send("server.version", ["Knatum", "1.4"], "meta", "version")
        await writer.drain()
        while pending:
            line = await asyncio.wait_for(reader.readline(), timeout=20)
            if not line:
                raise RuntimeError("Electrum closed the connection")
            message = json.loads(line)
            ident = message.get("id")
            if ident in pending:
                if message.get("error"):
                    raise RuntimeError("Electrum RPC error")
                responses[ident] = message.get("result")
                pending.pop(ident)
        version = responses.get(1)
        result: dict[str, Any] = {"server_version": version, "addresses": {}, "transactions": {}}
        pending.clear()
        responses.clear()
        for sh in body.script_hashes:
            await send("blockchain.scripthash.get_history", [sh], sh, "history")
            await send("blockchain.scripthash.listunspent", [sh], sh, "unspent")
        await writer.drain()
        while pending:
            line = await asyncio.wait_for(reader.readline(), timeout=45)
            if not line:
                raise RuntimeError("Electrum closed the connection")
            message = json.loads(line)
            ident = message.get("id")
            if ident in pending:
                if message.get("error"):
                    raise RuntimeError("Electrum rejected a wallet query")
                key, subkey = pending.pop(ident)
                result["addresses"].setdefault(key, {})[subkey] = message.get("result")
        txids = set()
        for sh, data in result["addresses"].items():
            for item in data.get("history") or []:
                txids.add(item.get("tx_hash"))
            for item in data.get("unspent") or []:
                txids.add(item.get("tx_hash"))
        txids.discard(None)
        if len(txids) > 1000:
            raise HTTPException(status_code=413, detail="Wallet scan returned more than 1000 transactions; narrow the address scan")
        pending.clear()
        for txid in txids:
            await send("blockchain.transaction.get", [txid, False], txid, "raw")
        await writer.drain()
        while pending:
            line = await asyncio.wait_for(reader.readline(), timeout=60)
            if not line:
                raise RuntimeError("Electrum closed the connection")
            message = json.loads(line)
            ident = message.get("id")
            if ident in pending:
                if message.get("error"):
                    raise RuntimeError("Electrum could not return a previous transaction")
                txid, _ = pending.pop(ident)
                result["transactions"][txid] = message.get("result")
        return result
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Electrum scan failed; check the server address, port and protocol") from None
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith(("/knots", "/datum")):
        return response
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    return response



def add_knatum_return_link(html: str) -> str:
    """Add a plain, CSP-safe way back to the Knatum workspace."""
    if 'id="knatum-return-nav"' in html:
        return html
    nav = '<nav id="knatum-return-nav" aria-label="Knatum navigation"><a href="/">← Back to Knatum</a></nav>'
    body = re.search(r"<body\b[^>]*>", html, flags=re.IGNORECASE)
    if body:
        return html[:body.end()] + nav + html[body.end():]
    return nav + html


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
    content_type = upstream.headers.get("content-type", "")
    if any(t in content_type for t in ("text/html", "text/css", "javascript", "application/json", "manifest")):
        try:
            body = content.decode("utf-8")
            for root in ("/api/", "/assets/", "/static/", "/favicon", "/manifest", "/_next/"):
                body = body.replace('"' + root, '"' + prefix + root)
                body = body.replace("'" + root, "'" + prefix + root)
                body = body.replace('href="' + root, 'href="' + prefix + root)
                body = body.replace('src="' + root, 'src="' + prefix + root)
                body = body.replace("url(" + root, "url(" + prefix + root)
            if "text/html" in content_type:
                body = add_knatum_return_link(body)
            content = body.encode("utf-8")
        except UnicodeDecodeError:
            pass
    response_headers = {}
    blocked = {"content-length", "content-encoding", "transfer-encoding", "connection", "keep-alive", "server", "date"}
    for key, value in upstream.headers.items():
        if key.lower() not in blocked and key.lower() != "location" and key.lower() != "set-cookie":
            response_headers[key] = value
    location = upstream.headers.get("location")
    if location:
        if location.startswith("/"):
            location = prefix + location
        elif location.startswith(upstream_base):
            location = prefix + location[len(upstream_base):]
        response_headers["location"] = location
    cookie = upstream.headers.get("set-cookie")
    if cookie:
        response_headers["set-cookie"] = cookie.replace("Path=/;", "Path=" + prefix + "/;")
    return Response(content, status_code=upstream.status_code, headers=response_headers)


@app.api_route("/knots", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def knots_root(request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return RedirectResponse("/knots/", status_code=307)


@app.api_route("/knots/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def knots_proxy(path: str, request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return await reverse_proxy(request, KNOTS_DASHBOARD_URL, "/knots", path)


@app.api_route("/datum", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_root(request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return RedirectResponse("/datum/", status_code=307)


@app.api_route("/datum/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def datum_proxy(path: str, request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
    return await reverse_proxy(request, DATUM_DASHBOARD_URL, "/datum", path)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "rpc_cookie": Path(RPC_COOKIE_FILE).is_file()}


@app.get("/api/node/status")
def node_status():
    chain = rpc("getblockchaininfo")
    network = rpc("getnetworkinfo")
    mempool = rpc("getmempoolinfo")
    return {"chain": chain, "network": {"connections": network.get("connections"), "subversion": network.get("subversion")},
            "mempool": {"size": mempool.get("size"), "bytes": mempool.get("bytes")}}


@app.post("/api/electrum/scan")
async def scan_electrum(body: ElectrumScan, request: Request):
    same_origin(request)
    return await electrum_scan(body)


@app.post("/api/node/finalize")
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


@app.post("/api/node/broadcast")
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
