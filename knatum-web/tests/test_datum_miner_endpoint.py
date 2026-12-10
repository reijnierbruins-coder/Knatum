from app.main import rewrite_datum_miner_endpoint_label


def test_datum_miner_server_info_has_blank_first_cell_and_correct_host_port():
    source = '<tr><td>Point Your Miner At:</td><td>stratum+tcp://192.168.1.208:23338</td></tr>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<tr><td></td><td>stratum+tcp://192.168.1.208:24338</td></tr>'
    )


def test_datum_miner_server_info_removes_label_case_insensitively():
    source = '<tr><td>POINT YOUR MINER AT:</td><td>stratum+tcp://10.0.0.8:12345</td></tr>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<tr><td></td><td>stratum+tcp://10.0.0.8:24338</td></tr>'
    )


def test_datum_miner_server_info_always_uses_published_host_port():
    source = '<p>stratum+tcp://miner.example:23338</p>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<p>stratum+tcp://miner.example:24338</p>'
    )
