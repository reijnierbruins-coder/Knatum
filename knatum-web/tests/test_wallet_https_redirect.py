from pathlib import Path


def test_wallet_workspace_redirects_http_to_same_host_https_only_for_wallet_routes():
    script = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "static"
        / "app.js"
    ).read_text()

    # Do not redirect the original Knots dashboard or local secure contexts.
    assert 'window.location.protocol === "http:"' in script
    assert "window.isSecureContext === false" in script
    assert 'window.location.pathname === "/wallet"' in script
    assert 'window.location.pathname === "/wallet/"' in script

    # Changing only the URL scheme preserves host, port, path, query and hash.
    assert "new URL(window.location.href)" in script
    assert 'secureUrl.protocol = "https:"' in script
    assert "window.location.replace(secureUrl.href)" in script
