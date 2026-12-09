from fastapi.testclient import TestClient

from app import main


def test_wallet_scan_matches_android_descriptor_wallet_flow(monkeypatch):
    calls = []
    xpub = "xpub" + "1" * 107
    used_address = "bc1qused"
    txid = "a" * 64

    def fake_rpc(method, params=None, timeout=None, wallet=None):
        calls.append((method, params, timeout, wallet))
        if method == "getblockchaininfo":
            return {"chain": "main", "blocks": 1000000, "bestblockhash": "b" * 64, "pruneheight": 999000}
        if method == "getblockheader":
            return {"header_version": 2, "time": 1700000000}
        if method == "listwallets":
            return []
        if method == "loadwallet":
            raise main.HTTPException(status_code=500, detail="not found")
        if method == "createwallet":
            return {"name": params[0]}
        if method == "getblockhash":
            return "c" * 64
        if method == "getdescriptorinfo":
            return {"descriptor": params[0] + "#12345678"}
        if method == "listdescriptors":
            return {"descriptors": []}
        if method == "importdescriptors":
            return [{"success": True, "warnings": []}, {"success": True, "warnings": []}]
        if method == "getwalletinfo":
            return {"private_keys_enabled": False, "descriptors": True,
                    "lastprocessedblock": {"height": 1000000}}
        if method == "getbalances":
            return {"watchonly": {"trusted": "0.00100000", "untrusted_pending": "0.00020000", "immature": "0"}}
        if method == "listtransactions":
            return [{"txid": txid, "category": "receive", "amount": 0.001, "address": used_address, "confirmations": 20}]
        if method == "listunspent":
            return [{"txid": txid, "vout": 0, "amount": 0.001, "height": 999990, "confirmations": 11,
                     "generated": False, "spendable": True, "safe": True, "address": used_address,
                     "scriptPubKey": "0014" + "00" * 20}]
        if method == "listreceivedbyaddress":
            return [{"address": used_address, "amount": 0.001, "confirmations": 20}]
        if method == "listsinceblock":
            return {"transactions": [{"txid": txid, "address": used_address}]}
        if method == "deriveaddresses":
            if params[1] == [0, 4999]:
                branch = 0 if "/0/*)" in params[0] else 1
                first = used_address if branch == 0 else "bc1qchangeused"
                return [first] + [f"bc1q{branch}{i:04d}" for i in range(1, 5000)]
            if params[1] == [1, 1]:
                return ["bc1qnext"]
            raise AssertionError(f"Unexpected deriveaddresses range: {params[1]}")
        if method == "gettransaction":
            return {"time": 1700000100, "blocktime": 1700000100, "confirmations": 20}
        raise AssertionError(f"Unexpected RPC method: {method}")

    monkeypatch.setattr(main, "rpc", fake_rpc)
    client = TestClient(main.app)
    response = client.post(
        "/knatum-api/wallet/scan",
        json={"account_xpub": xpub, "fingerprint": "deadbeef", "range_end": 5000},
        headers={"Origin": "http://testserver"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["balances"] == {"confirmed": "0.00100000", "pending": "0.00020000", "immature": "0"}
    assert data["history_available"] is True
    assert data["history_count"] == 1
    assert data["used_addresses"] == [{"address": used_address, "branch": 0, "index": 0}]
    assert data["next_receive_index"] == 1
    assert data["next_change_index"] == 0
    assert data["unspents"][0]["value_sats"] == 100000
    assert data["unspents"][0]["spendable"] is True
    assert "scantxoutset" not in [call[0] for call in calls]
    assert "importdescriptors" in [call[0] for call in calls]
    assert "rescanblockchain" not in [call[0] for call in calls]  # importdescriptors already scanned
    assert "listtransactions" in [call[0] for call in calls]
    assert "listsinceblock" in [call[0] for call in calls]
    assert all(call[3] == data["wallet_name"] for call in calls if call[0] in {
        "listdescriptors", "importdescriptors", "getwalletinfo", "getbalances",
        "listtransactions", "listunspent", "listreceivedbyaddress", "listsinceblock", "gettransaction"
    })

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
