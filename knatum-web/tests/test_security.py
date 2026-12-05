import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.main import add_knatum_return_link, same_origin


def _request(origin: str, host: str = "umbrel.local") -> Request:
    return Request({
        "type": "http",
        "method": "POST",
        "path": "/api/wallet/scan",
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


def test_dashboard_proxy_injects_navigation_without_an_iframe():
    html = "<!doctype html><html><head></head><body class='dashboard'><main>Knots</main></body></html>"
    result = add_knatum_return_link(html)
    assert 'id="knatum-global-nav"' in result
    assert 'href="/datum/"' in result
    assert 'href="/wallet#watch"' in result
    assert 'href="/wallet#signer"' in result
    assert 'href="/knatum-assets/nav.css"' in result
    assert result.index('id="knatum-global-nav"') < result.index("<main>")


def test_dashboard_proxy_does_not_duplicate_navigation():
    html = '<html><head></head><body><nav id="knatum-global-nav">Links</nav></body></html>'
    assert add_knatum_return_link(html).count('id="knatum-global-nav"') == 1


def test_dashboard_proxy_handles_html_without_body_tag():
    result = add_knatum_return_link("<main>Dashboard</main>")
    assert 'id="knatum-global-nav"' in result


def test_wallet_and_signer_navigation_has_native_fallbacks():
    from pathlib import Path

    static = Path(__file__).resolve().parents[1] / "app" / "static"
    html = (static / "index.html").read_text()
    assert 'href="/wallet#watch"' in html
    assert 'href="/wallet#signer"' in html
    assert 'href="/"' in html
    assert 'href="/datum/"' in html
    assert "<iframe" not in html
    app_js = (static / "app.js").read_text()
    assert 'activateTab("watch")' in app_js
    assert "/knatum-api/wallet/scan" in app_js
