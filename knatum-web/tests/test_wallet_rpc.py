from fastapi.testclient import TestClient

from app import main


def test_wallet_scan_uses_knots_rpc_descriptors(monkeypatch):
    calls = []

    def fake_rpc(method, params=None, timeout=None):
        calls.append((method, params, timeout))
        if method == "getdescriptorinfo":
            return {"descriptor": params[0] + "#12345678"}
        if method == "scantxoutset":
            return {
                "success": True,
                "height": 120,
                "bestblock": "b" * 64,
                "unspents": [{
                    "desc": "wpkh([deadbeef/84h/0h/0h]xpub" + "1" * 107 + "/0/7)#12345678",
                    "txid": "a" * 64,
                    "vout": 1,
                    "amount": 0.001,
                    "height": 100,
                }],
            }
        if method == "gettxout":
            return {
                "confirmations": 21,
                "coinbase": False,
                "scriptPubKey": {"hex": "0014" + "00" * 20},
            }
        raise AssertionError(f"Unexpected RPC method: {method}")

    monkeypatch.setattr(main, "rpc", fake_rpc)
    client = TestClient(main.app)
    response = client.post(
        "/api/wallet/scan",
        json={"account_xpub": "xpub" + "1" * 107, "fingerprint": "deadbeef", "range_end": 999},
        headers={"Origin": "http://testserver"},
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["height"] == 120
    assert data["history_available"] is False
    assert data["unspents"] == [{
        "txid": "a" * 64,
        "vout": 1,
        "branch": 0,
        "index": 7,
        "value_sats": 100000,
        "height": 100,
        "confirmations": 21,
        "coinbase": False,
        "script_pub_key": "0014" + "00" * 20,
    }]
    assert [call[0] for call in calls] == ["getdescriptorinfo", "getdescriptorinfo", "scantxoutset", "gettxout"]
    scan_descriptors = calls[2][1][1]
    assert len(scan_descriptors) == 2
    assert scan_descriptors[0]["range"] == [0, 999]
    assert scan_descriptors[1]["range"] == [0, 999]
    assert calls[2][2] == 900


def test_wallet_scan_rejects_private_or_non_mainnet_keys(monkeypatch):
    client = TestClient(main.app)
    response = client.post(
        "/api/wallet/scan",
        json={"account_xpub": "xprv" + "1" * 107, "fingerprint": "deadbeef"},
        headers={"Origin": "http://testserver"},
    )
    assert response.status_code == 400
