import asyncio

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.main import _allowed_ip, add_knatum_return_link, same_origin, validate_electrum_host


def test_private_and_tailscale_addresses_allowed():
    assert _allowed_ip("192.168.1.10")
    assert _allowed_ip("10.21.21.70")
    assert _allowed_ip("100.90.1.2")
    assert _allowed_ip("127.0.0.1")


def test_public_and_unspecified_addresses_rejected():
    assert not _allowed_ip("8.8.8.8")
    assert not _allowed_ip("1.1.1.1")
    assert not _allowed_ip("0.0.0.0")
    assert not _allowed_ip("192.0.2.1")


def test_electrum_connection_rejects_public_ip():
    with pytest.raises(HTTPException) as exc:
        asyncio.run(validate_electrum_host("8.8.8.8", 50001))
    assert exc.value.status_code == 400


def _request(origin: str, host: str = "umbrel.local") -> Request:
    return Request({
        "type": "http",
        "method": "POST",
        "path": "/api/electrum/scan",
        "query_string": b"",
        "headers": [(b"origin", origin.encode()), (b"host", host.encode())],
        "scheme": "http",
        "server": (host, 80),
        "client": ("127.0.0.1", 12345),
    })


def test_same_origin_request_allowed():
    same_origin(_request("http://umbrel.local"))


def test_cross_origin_request_rejected():
    with pytest.raises(HTTPException) as exc:
        same_origin(_request("https://attacker.example"))
    assert exc.value.status_code == 403


def test_dashboard_proxy_adds_a_return_link():
    html = "<!doctype html><html><body class='dashboard'><main>Knots</main></body></html>"
    result = add_knatum_return_link(html)
    assert '<a href="/">← Back to Knatum</a>' in result
    assert result.index('id="knatum-return-nav"') < result.index("<main>")


def test_dashboard_proxy_does_not_duplicate_return_link():
    html = '<html><body><nav id="knatum-return-nav">Back</nav></body></html>'
    assert add_knatum_return_link(html).count('id="knatum-return-nav"') == 1


def test_dashboard_proxy_handles_html_without_body_tag():
    result = add_knatum_return_link("<main>Dashboard</main>")
    assert result.startswith('<nav id="knatum-return-nav"')


def test_wallet_and_signer_navigation_has_native_fallbacks():
    from pathlib import Path

    static = Path(__file__).resolve().parents[1] / "app" / "static"
    html = (static / "index.html").read_text()
    css = (static / "styles.css").read_text()
    assert 'href="#watch"' in html
    assert 'href="#signer"' in html
    assert 'href="/knots/"' in html
    assert 'href="/datum/"' in html
    assert ".panel:target{display:block}" in css
