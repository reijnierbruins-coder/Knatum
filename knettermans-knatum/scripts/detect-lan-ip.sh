#!/usr/bin/env bash
set -euo pipefail

# Prefer the source address selected by the host's default IPv4 route. This
# is the address the Umbrel device uses on its LAN and follows DHCP changes.
candidate=""
if command -v ip >/dev/null 2>&1; then
  candidate="$(ip -4 route show default 2>/dev/null | awk '
    { for (i = 1; i < NF; i++) if ($i == "src") { print $(i + 1); exit } }
  ' || true)"
  if [[ -z "${candidate}" ]]; then
    candidate="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '
      { for (i = 1; i < NF; i++) if ($i == "src") { print $(i + 1); exit } }
    ' || true)"
  fi
fi

# Only advertise an RFC1918 IPv4 address. This avoids publishing loopback,
# link-local, IPv6, or a VPN/CGNAT address as the miner's LAN endpoint.
python3 - "${candidate}" <<'PY'
import ipaddress
import sys

try:
    address = ipaddress.IPv4Address(sys.argv[1])
except ipaddress.AddressValueError:
    raise SystemExit(1)

lan_ranges = (
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
)
if not any(address in network for network in lan_ranges):
    raise SystemExit(1)
print(address)
PY
