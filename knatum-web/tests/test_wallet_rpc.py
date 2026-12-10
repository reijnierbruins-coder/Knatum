from fastapi.testclient import TestClient

from app import main


def test_wallet_scan_matches_android_descriptor_wallet_flow(monkeypatch):
    calls = []
    xpub = "xpub" + "1" * 107
    txids = ["a" * 64, "b" * 64]
    used_by_path = {
        (0, 0): "bc1qrecv0000",
        (0, 3): "bc1qrecv0003",
        (1, 2): "bc1qchange002",
    }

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
            return [
                {"txid": txids[0], "category": "receive", "amount": 0.001, "address": used_by_path[(0, 0)],
                 "confirmations": 20, "time": 1700000100, "blocktime": 1700000100},
                {"txid": txids[1], "category": "receive", "amount": 0.002, "address": used_by_path[(0, 3)],
                 "confirmations": 10, "time": 1700000200, "blocktime": 1700000200},
            ]
        if method == "listunspent":
            return [{"txid": txids[1], "vout": 1, "amount": 0.002, "height": 999990, "confirmations": 11,
                     "generated": False, "spendable": True, "safe": True, "address": used_by_path[(0, 3)],
                     "scriptPubKey": "0014" + "00" * 20}]
        if method == "listreceivedbyaddress":
            return [
                {"address": used_by_path[(0, 0)], "amount": 0.001, "confirmations": 20},
                {"address": used_by_path[(0, 3)], "amount": 0.002, "confirmations": 10},
            ]
        if method == "listsinceblock":
            return {"transactions": [{"txid": txids[0], "address": used_by_path[(0, 0)]},
                                     {"txid": txids[1], "address": used_by_path[(0, 3)]},
                                     {"txid": "c" * 64, "address": used_by_path[(1, 2)]}]}
        if method == "deriveaddresses":
            descriptor, address_range = params
            assert "#" in descriptor, "deriveaddresses must receive a checksummed descriptor"
            assert "/*" in descriptor, "deriveaddresses must receive a ranged descriptor"
            if address_range[0] == address_range[1]:
                return ["bc1qnext"]
            branch = 0 if "/0/*)" in descriptor else 1
            first, last = address_range
            return [used_by_path.get((branch, index), f"bc1q{branch}{index:04d}")
                    for index in range(first, last + 1)]
        if method == "gettransaction":
            raise AssertionError("History transaction timestamps should not require per-transaction RPC calls")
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
    assert data["history_count"] == 2
    assert data["used_addresses"] == [
        {"address": used_by_path[(0, 0)], "branch": 0, "index": 0},
        {"address": used_by_path[(0, 3)], "branch": 0, "index": 3},
        {"address": used_by_path[(1, 2)], "branch": 1, "index": 2},
    ]
    assert data["next_receive_index"] == 4
    assert data["next_change_index"] == 3
    assert data["unspents"][0]["value_sats"] == 200000
    assert data["unspents"][0]["spendable"] is True
    assert "scantxoutset" not in [call[0] for call in calls]
    assert "importdescriptors" in [call[0] for call in calls]
    assert "rescanblockchain" not in [call[0] for call in calls]
    assert "gettransaction" not in [call[0] for call in calls]
    assert len([call for call in calls if call[0] == "deriveaddresses"]) == 5
    assert all(call[3] == data["wallet_name"] for call in calls if call[0] in {
        "listdescriptors", "importdescriptors", "getwalletinfo", "getbalances",
        "listtransactions", "listunspent", "listreceivedbyaddress", "listsinceblock"
    })


def test_wallet_scan_resumes_from_last_processed_block(monkeypatch):
    import hashlib

    xpub = "xpub" + "1" * 107
    wallet_name = "knettermans_watchonly_deadbeef_" + hashlib.sha256(xpub.encode()).hexdigest()[:8]
    descriptors = {
        f"wpkh([deadbeef/84h/0h/0h]{xpub}/0/*)#12345678",
        f"wpkh([deadbeef/84h/0h/0h]{xpub}/1/*)#12345678",
    }
    calls = []
    wallet_info_count = 0

    def fake_rpc(method, params=None, timeout=None, wallet=None):
        nonlocal wallet_info_count
        calls.append((method, params, wallet))
        if method == "getblockchaininfo":
            return {"chain": "main", "blocks": 1000000, "bestblockhash": "b" * 64, "pruneheight": 999000}
        if method == "getblockheader":
            return {"header_version": 2, "time": 1700000000}
        if method == "listwallets":
            return [wallet_name]
        if method == "getblockhash":
            return "c" * 64
        if method == "getdescriptorinfo":
            return {"descriptor": params[0] + "#12345678"}
        if method == "listdescriptors":
            return {"descriptors": [{"desc": item} for item in descriptors]}
        if method == "getwalletinfo":
            wallet_info_count += 1
            height = 999990 if wallet_info_count == 1 else 1000000
            return {"private_keys_enabled": False, "descriptors": True,
                    "lastprocessedblock": {"height": height}}
        if method == "rescanblockchain":
            return {"start_height": params[0], "stop_height": params[1]}
        if method == "getbalances":
            return {"watchonly": {"trusted": "0", "untrusted_pending": "0", "immature": "0"}}
        if method in {"listtransactions", "listunspent", "listreceivedbyaddress"}:
            return []
        if method == "listsinceblock":
            return {"transactions": []}
        if method == "deriveaddresses":
            descriptor, address_range = params
            assert "#" in descriptor, "deriveaddresses must receive a checksummed descriptor"
            assert "/*" in descriptor, "deriveaddresses must receive a ranged descriptor"
            if address_range[0] == address_range[1]:
                return ["bc1qnext"]
            first, last = address_range
            return [f"bc1q{0 if '/0/*)' in descriptor else 1}{index:04d}" for index in range(first, last + 1)]
        raise AssertionError(f"Unexpected RPC method: {method}")

    monkeypatch.setattr(main, "rpc", fake_rpc)
    client = TestClient(main.app)
    response = client.post(
        "/knatum-api/wallet/scan",
        json={"account_xpub": xpub, "fingerprint": "deadbeef"},
        headers={"Origin": "http://testserver"},
    )
    assert response.status_code == 200, response.text
    rescan = next(call for call in calls if call[0] == "rescanblockchain")
    assert rescan[1] == [999991, 1000000]
    assert response.json()["incremental_rescan_start"] == 999991



def test_create_psbt_derives_change_address_from_checksummed_ranged_descriptor(monkeypatch):
    import hashlib

    xpub = "xpub" + "1" * 107
    wallet_name = "knettermans_watchonly_deadbeef_" + hashlib.sha256(xpub.encode()).hexdigest()[:8]
    calls = []

    def fake_rpc(method, params=None, timeout=None, wallet=None):
        calls.append((method, params, timeout, wallet))
        if method == "listwallets":
            return [wallet_name]
        if method == "getdescriptorinfo":
            return {"descriptor": "wpkh([deadbeef/84h/0h/0h]" + xpub + "/1/*)#12345678"}
        if method == "deriveaddresses":
            descriptor, address_range = params
            assert "#" in descriptor
            assert "/*" in descriptor
            assert address_range == [7, 7]
            return ["bc1qchange0007"]
        if method == "getaddressinfo":
            assert params == ["bc1qchange0007"]
            return {"ismine": True}
        if method == "walletcreatefundedpsbt":
            return {"psbt": "unsigned-psbt", "fee": 0.00001, "changepos": 1}
        if method == "walletprocesspsbt":
            return {"psbt": "processed-psbt", "complete": False}
        raise AssertionError(f"Unexpected RPC method: {method}")

    monkeypatch.setattr(main, "rpc", fake_rpc)
    client = TestClient(main.app)
    response = client.post(
        "/knatum-api/wallet/create-psbt",
        json={
            "account_xpub": xpub,
            "fingerprint": "deadbeef",
            "destination": "bc1qrecipient0000000000000000000000000000000",
            "amount_sats": 100000,
            "fee_rate_sat_vb": "2",
            "change_index": 7,
            "selected_outpoints": [],
        },
        headers={"Origin": "http://testserver"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["change_address"] == "bc1qchange0007"
    assert response.json()["psbt"] == "processed-psbt"
    derive_call = next(call for call in calls if call[0] == "deriveaddresses")
    assert derive_call[3] is None

def test_wallet_unlock_releases_all_reserved_outputs(monkeypatch):
    import hashlib

    xpub = "xpub" + "1" * 107
    wallet_name = "knettermans_watchonly_deadbeef_" + hashlib.sha256(xpub.encode()).hexdigest()[:8]
    calls = []

    def fake_rpc(method, params=None, timeout=None, wallet=None):
        calls.append((method, params, wallet))
        if method == "listwallets":
            return [wallet_name]
        if method == "lockunspent":
            assert params == [True]
            assert wallet == wallet_name
            return True
        raise AssertionError(f"Unexpected RPC method: {method}")

    monkeypatch.setattr(main, "rpc", fake_rpc)
    client = TestClient(main.app)
    response = client.post(
        "/knatum-api/wallet/unlock",
        json={"account_xpub": xpub, "fingerprint": "deadbeef"},
        headers={"Origin": "http://testserver"},
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"wallet_name": wallet_name, "unlocked": True}
    assert [call[0] for call in calls] == ["listwallets", "lockunspent"]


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
