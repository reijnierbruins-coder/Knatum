from app.main import rewrite_datum_miner_endpoint_label


def test_datum_miner_server_info_keeps_label_and_changes_only_the_port():
    source = '<tr><td>Point Your Miner At:</td><td>stratum+tcp://192.168.1.208:23338</td></tr>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<tr><td>Point Your Miner At:</td><td>stratum+tcp://192.168.1.208:24338</td></tr>'
    )


def test_datum_miner_server_info_preserves_original_label_casing():
    source = '<tr><td>POINT YOUR MINER AT:</td><td>stratum+tcp://10.0.0.8:23338</td></tr>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<tr><td>POINT YOUR MINER AT:</td><td>stratum+tcp://10.0.0.8:24338</td></tr>'
    )


def test_datum_miner_server_info_changes_endpoint_port_without_other_text_changes():
    source = '<p>Point your miner at: stratum+tcp://miner.example:23338</p>'
    assert rewrite_datum_miner_endpoint_label(source) == (
        '<p>Point your miner at: stratum+tcp://miner.example:24338</p>'
    )
