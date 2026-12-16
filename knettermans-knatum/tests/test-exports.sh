#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEST_ROOT="$(mktemp -d)"
trap 'rm -rf "${TEST_ROOT}"' EXIT
APP_DIR="${TEST_ROOT}/app-data/knettermans-knatum"
mkdir -p "${APP_DIR}"
(
  export EXPORTS_APP_DIR="${APP_DIR}"
  export EXPORTS_APP_ID="knettermans-knatum"
  source "${REPO_ROOT}/knettermans-knatum/exports.sh"
  [[ "${APP_KNATUM_MODE}" == "standalone" ]]
  [[ "${APP_KNATUM_KNOTS_NODE_IP}" == "10.21.21.70" ]]
  [[ "${APP_KNATUM_DATUM_IP}" == "10.21.21.71" ]]
  [[ "${APP_KNATUM_KNOTS_P2P_PORT}" == "18446" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_PORT}" == "18447" ]]
  [[ "${APP_KNATUM_KNOTS_P2P_WHITEBIND_PORT}" == "18448" ]]
  [[ "${APP_KNATUM_KNOTS_P2P_HOST_PORT}" == "19446" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_HOST_PORT}" == "19447" ]]
  [[ "${APP_KNATUM_DATUM_API_PORT}" == "7153" ]]
  [[ "${APP_KNATUM_DATUM_STRATUM_HOST_PORT}" == "24338" ]]
  [[ "${APP_KNATUM_KNOTS_DATA_DIR}" == "${APP_DIR}/data/knots" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_USER}" == "knatum" ]]
  [[ -s "${APP_DIR}/.knatum.env" ]]
  [[ "$(stat -c %a "${APP_DIR}/.knatum.env")" == "600" ]]
)

# The advertised Stratum host is discovered from the host's default route.
MOCK_BIN="${TEST_ROOT}/mock-bin"
mkdir -p "${MOCK_BIN}"
cat > "${MOCK_BIN}/ip" <<'MOCK_IP'
#!/usr/bin/env bash
if [[ "$*" == "-4 route show default" ]]; then
  echo "default via 192.168.50.1 dev eth0 proto dhcp src 192.168.50.23 metric 100"
elif [[ "$*" == "-4 route get 1.1.1.1" ]]; then
  echo "1.1.1.1 via 192.168.50.1 dev eth0 src 192.168.50.23"
fi
MOCK_IP
chmod +x "${MOCK_BIN}/ip"
DETECTED_IP="$(PATH="${MOCK_BIN}:${PATH}" bash "${REPO_ROOT}/knettermans-knatum/scripts/detect-lan-ip.sh")"
[[ "${DETECTED_IP}" == "192.168.50.23" ]]

# Confirm the fixed public port maps to DATUM's actual internal Stratum port.
grep -Fq '"${APP_KNATUM_DATUM_STRATUM_HOST_PORT}:23338"' "${REPO_ROOT}/knettermans-knatum/docker-compose.yml"
FORBIDDEN_IP="192.168.1.$((208))"
! grep -R -Fq "${FORBIDDEN_IP}" "${REPO_ROOT}/knettermans-knatum"

echo "Knatum standalone exports and dynamic Stratum endpoint tests passed."
