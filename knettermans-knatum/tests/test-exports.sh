#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEST_ROOT="$(mktemp -d)"
trap 'rm -rf "${TEST_ROOT}"' EXIT
ROOT="${TEST_ROOT}/umbrel"
APP_DIR="${ROOT}/app-data/knettermans-knatum"
mkdir -p "${ROOT}/app-data/knettermans-knots/data" "${ROOT}/app-data/knettermans-datum" "${APP_DIR}"
cat > "${ROOT}/app-data/knettermans-knots/.env" <<'ENV'
export APP_KNETTERMANS_KNOTS_RPC_USER='old-node-user'
export APP_KNETTERMANS_KNOTS_RPC_PASS='old-node-pass'
ENV
(
  export UMBREL_ROOT="${ROOT}"
  export EXPORTS_APP_DIR="${APP_DIR}"
  export EXPORTS_APP_ID="knettermans-knatum"
  # shellcheck disable=SC1090
  source "${REPO_ROOT}/knettermans-knatum/exports.sh"
  [[ "${APP_KNATUM_MODE}" == "bundled-standalone" ]]
  [[ "${COMPOSE_PROFILES}" == "bundled-knots,bundled-datum" ]]
  [[ "${APP_KNATUM_KNOTS_NODE_IP}" == "10.21.21.70" ]]
  [[ "${APP_KNATUM_DATUM_IP}" == "10.21.21.71" ]]
  [[ "${APP_KNATUM_KNOTS_P2P_PORT}" == "18446" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_PORT}" == "18447" ]]
  [[ "${APP_KNATUM_KNOTS_P2P_HOST_PORT}" == "19446" ]]
  [[ "${APP_KNATUM_DATUM_API_PORT}" == "7153" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_HOST_PORT}" == "19447" ]]
  [[ "${APP_KNATUM_DATUM_STRATUM_HOST_PORT}" == "24338" ]]
  [[ "${APP_KNATUM_KNOTS_DATA_DIR}" == "${APP_DIR}/data/knots" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_USER}" == "knatum" ]]
  [[ "${APP_KNATUM_KNOTS_RPC_PASS}" != "old-node-pass" ]]
  [[ -s "${APP_DIR}/.knatum.env" ]]
  [[ "$(stat -c '%a' "${APP_DIR}/.knatum.env")" == "600" ]]
)
echo "Knatum standalone profile tests passed."
