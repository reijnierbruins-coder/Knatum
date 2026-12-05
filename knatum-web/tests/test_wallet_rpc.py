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
        "/knatum-api/wallet/scan",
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
        "/knatum-api/wallet/scan",
        json={"account_xpub": "xprv" + "1" * 107, "fingerprint": "deadbeef"},
        headers={"Origin": "http://testserver"},
    )
    assert response.status_code == 400


def test_datum_status_returns_worker_and_template_data(monkeypatch):
    import httpx

    class FakeResponse:
        def __init__(self, payload, status_code=200):
            self._payload = payload
            self.status_code = status_code

        def raise_for_status(self):
            if self.status_code >= 400:
                raise httpx.HTTPStatusError("bad response", request=None, response=None)

        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url):
            if url.endswith("/umbrel-api"):
                return FakeResponse({"type": "four-stats", "items": [
                    {"title": "Connections", "text": "3", "subtext": "Worker"},
                    {"title": "Hashrate", "text": "1.25", "subtext": "TH/s"},
                    {"title": "Block template reward", "text": "3.125", "subtext": "XBT"},
                    {"title": "Shares (A/R)", "text": "20 / 2", "subtext": ""},
                ]})
            return FakeResponse({"block_height": 980000, "block_value": 312500000, "tx_count": 120})

    monkeypatch.setattr(main.httpx, "AsyncClient", FakeClient)
    client = TestClient(main.app)
    response = client.get("/knatum-api/datum/status")

    assert response.status_code == 200
    data = response.json()
    assert data["online"] is True
    assert data["stats"]["Connections"]["text"] == "3"
    assert data["job"] == {"height": 980000, "reward_xbt": 3.125, "transactions": 120}
