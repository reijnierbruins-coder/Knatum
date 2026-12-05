import ipaddress
from app.main import _allowed_ip


def test_private_and_tailscale_addresses_allowed():
    assert _allowed_ip("192.168.1.10")
    assert _allowed_ip("10.21.21.70")
    assert _allowed_ip("100.90.1.2")


def test_public_electrum_hosts_rejected():
    assert not _allowed_ip("8.8.8.8")
    assert not _allowed_ip("1.1.1.1")
