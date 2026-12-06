import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.main import add_knatum_bottom_nav_loader, same_origin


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


def test_dashboard_proxy_loads_native_bottom_navigation_adapter():
    html = "<!doctype html><html><head></head><body><main>Knots</main></body></html>"
    result = add_knatum_bottom_nav_loader(html)
    assert 'src="/knatum-assets/bottom-nav.js"' in result
    assert "knatum-global-nav" not in result
    assert result.index("bottom-nav.js") < result.index("<body>")


def test_dashboard_proxy_does_not_duplicate_bottom_nav_adapter():
    html = '<html><head><script defer src="/knatum-assets/bottom-nav.js"></script></head><body>Knots</body></html>'
    assert add_knatum_bottom_nav_loader(html).count("bottom-nav.js") == 1


def test_dashboard_proxy_handles_html_without_head_or_body():
    result = add_knatum_bottom_nav_loader("<main>Dashboard</main>")
    assert 'src="/knatum-assets/bottom-nav.js"' in result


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



def test_root_proxy_loads_bottom_nav_adapter_and_assets(monkeypatch):
    import httpx
    from fastapi.testclient import TestClient
    from app import main

    upstream_html = (
        "<!doctype html><html><head><title>Knots</title></head>"
        "<body><div id='app'>Original Knots dashboard</div></body></html>"
    )

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def request(self, method, url, **kwargs):
            return httpx.Response(
                200,
                headers={"content-type": "text/html; charset=utf-8"},
                content=upstream_html,
                request=httpx.Request(method, url),
            )

    monkeypatch.setattr(main.httpx, "AsyncClient", FakeAsyncClient)
    with TestClient(main.app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert response.headers["x-knatum-bottom-navigation"] == "loader-injected"
        assert 'src="/knatum-assets/bottom-nav.js"' in response.text
        assert "knatum-global-nav" not in response.text
        script = client.get("/knatum-assets/bottom-nav.js")
        assert script.status_code == 200
        assert "cloneNode" not in script.text
        assert "data-knatum-native-link" in script.text
        for label in ("Home", "Insights", "Settings", "Datum", "Wallet", "Signer"):
            assert label in script.text
        for logo in ("datum.jpg", "watch-only.webp", "offline-signer.webp"):
            asset = client.get(f"/knatum-assets/logos/{logo}")
            assert asset.status_code == 200
            assert len(asset.content) > 100
