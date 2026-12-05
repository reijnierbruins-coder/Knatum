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


def test_dashboard_proxy_adds_a_return_link():
    html = "<!doctype html><html><body class='dashboard'><main>Knots</main></body></html>"
    result = add_knatum_return_link(html)
    assert '<a href="/" target="_top">← Back to Knatum</a>' in result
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
    assert 'src="/knots/"' in html
    assert 'src="/datum/"' in html
    assert 'href="#knots"' in html
    assert 'href="#datum"' in html
    app_js = (static / "app.js").read_text()
    assert 'activateTab("knots")' in app_js
    assert "setDashboardLinks" not in app_js
    assert ".panel:target{display:block}" in css
