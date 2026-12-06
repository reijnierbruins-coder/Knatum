import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.main import same_origin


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



def test_root_proxy_does_not_inject_runtime_navigation(monkeypatch):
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
        assert response.text == upstream_html
        assert "bottom-nav.js" not in response.text
        assert "x-knatum-bottom-navigation" not in response.headers
        for logo in ("datum.jpg", "watch-only.webp", "offline-signer.webp"):
            asset = client.get(f"/knatum-assets/logos/{logo}")
            assert asset.status_code == 200
            assert len(asset.content) > 100
