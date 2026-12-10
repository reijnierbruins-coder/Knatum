from app.main import rewrite_datum_miner_endpoint_label


def test_datum_miner_endpoint_heading_uses_requested_wording():
    source = '<div>Point Your Miner At: stratum+tcp://192.168.50.23:23338</div>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<div>Point your miner at: stratum+tcp://192.168.50.23:24338</div>'
    )


def test_datum_miner_endpoint_heading_is_case_insensitive():
    source = '<div>POINT YOUR MINER AT: stratum+tcp://10.0.0.8:23338</div>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<div>Point your miner at: stratum+tcp://10.0.0.8:24338</div>'
    )


def test_datum_miner_endpoint_always_displays_published_port():
    source = '<p>Point your miner at: stratum+tcp://miner.example:12345</p>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<p>Point your miner at: stratum+tcp://miner.example:24338</p>'
    )
