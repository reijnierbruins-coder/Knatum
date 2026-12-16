#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEST_ROOT="$(mktemp -d)"
trap 'rm -rf "${TEST_ROOT}"' EXIT
HELPER="${REPO_ROOT}/knettermans-knatum/hooks/ensure-tor-control-env"
APP_DATA_DIR="${TEST_ROOT}/app-data"

# Simulate an existing installation upgraded from a version that had no
# tor-control.env. The start-time helper must create it without reinstalling.
APP_DATA_DIR="${APP_DATA_DIR}" bash "${HELPER}"
FILE="${APP_DATA_DIR}/tor-control.env"
grep -Eq '^TOR_CONTROL_PASSWORD=[0-9a-f]{64}$' "${FILE}"
[[ "$(stat -c %a "${FILE}")" == "600" ]]
FIRST_VALUE="$(cat "${FILE}")"

# A valid secret is persistent across restarts.
APP_DATA_DIR="${APP_DATA_DIR}" bash "${HELPER}"
[[ "$(cat "${FILE}")" == "${FIRST_VALUE}" ]]

# A malformed file is repaired atomically with a new valid secret.
printf 'TOR_CONTROL_PASSWORD=broken\n' > "${FILE}"
APP_DATA_DIR="${APP_DATA_DIR}" bash "${HELPER}"
grep -Eq '^TOR_CONTROL_PASSWORD=[0-9a-f]{64}$' "${FILE}"
[[ "$(stat -c %a "${FILE}")" == "600" ]]
[[ "$(cat "${FILE}")" != "TOR_CONTROL_PASSWORD=broken" ]]

echo "Knatum Tor credential first-install and upgrade-recovery tests passed."
