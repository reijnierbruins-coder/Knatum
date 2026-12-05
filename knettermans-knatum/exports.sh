#!/bin/bash
# Keep this file safe to source under set -euo pipefail.

export APP_KNATUM_KNOTS_NODE_IP="10.21.21.70"
export APP_KNATUM_DATUM_IP="10.21.21.71"
export APP_KNATUM_WEB_IP="10.21.21.72"
export APP_KNATUM_TOR_IP="10.21.22.70"
export APP_KNATUM_I2P_IP="10.21.22.71"

export APP_KNATUM_KNOTS_P2P_PORT="18456"
export APP_KNATUM_KNOTS_RPC_PORT="18457"
export APP_KNATUM_KNOTS_P2P_WHITEBIND_PORT="18458"
export APP_KNATUM_KNOTS_TOR_PORT="18356"
export APP_KNATUM_KNOTS_ZMQ_RAWBLOCK_PORT="48362"
export APP_KNATUM_KNOTS_ZMQ_RAWTX_PORT="48363"
export APP_KNATUM_KNOTS_ZMQ_HASHBLOCK_PORT="48364"
export APP_KNATUM_KNOTS_ZMQ_SEQUENCE_PORT="48365"
export APP_KNATUM_KNOTS_ZMQ_HASHTX_PORT="48366"

# Non-conflicting host ports while the previous separate apps remain installed.
export APP_KNATUM_KNOTS_DASHBOARD_PORT="7156"
export APP_KNATUM_DATUM_DASHBOARD_PORT="7157"
export APP_KNATUM_DATUM_STRATUM_PORT="23339"

KNATUM_ENV_FILE="${EXPORTS_APP_DIR}/.knatum.env"
if [[ -f "${KNATUM_ENV_FILE}" ]]; then . "${KNATUM_ENV_FILE}"; fi

# During migration, reuse the old Knots RPC pair if its app data is still present.
# The old bitcoin.conf contains the salted rpcauth derived from this pair; reusing
# it avoids changing RPC authentication merely because the app ID changed.
if [[ -z "${APP_KNATUM_KNOTS_RPC_USER:-}" || -z "${APP_KNATUM_KNOTS_RPC_PASS:-}" ]]; then
  OLD_ENV_FILE="${HOME}/umbrel/app-data/knettermans-knots/.env"
  if [[ -f "${OLD_ENV_FILE}" ]]; then
    # shellcheck disable=SC1090
    . "${OLD_ENV_FILE}"
    APP_KNATUM_KNOTS_RPC_USER="${APP_KNETTERMANS_KNOTS_RPC_USER:-${BITCOIN_RPC_USER:-}}"
    APP_KNATUM_KNOTS_RPC_PASS="${APP_KNETTERMANS_KNOTS_RPC_PASS:-${BITCOIN_RPC_PASS:-}}"
  fi
fi
if [[ -z "${APP_KNATUM_KNOTS_RPC_USER:-}" || -z "${APP_KNATUM_KNOTS_RPC_PASS:-}" ]]; then
  APP_KNATUM_KNOTS_RPC_USER="knatum"
  APP_KNATUM_KNOTS_RPC_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(36))')"
fi
umask 077
{
  printf "export APP_KNATUM_KNOTS_RPC_USER='%s'\n" "$APP_KNATUM_KNOTS_RPC_USER"
  printf "export APP_KNATUM_KNOTS_RPC_PASS='%s'\n" "$APP_KNATUM_KNOTS_RPC_PASS"
} > "${KNATUM_ENV_FILE}"
export APP_KNATUM_KNOTS_RPC_USER APP_KNATUM_KNOTS_RPC_PASS
export APP_KNATUM_KNOTS_DATA_DIR="${EXPORTS_APP_DIR}/data/knots"

export APP_KNATUM_KNOTS_P2P_HIDDEN_SERVICE="$(cat "${EXPORTS_APP_DIR}/tor/app-${APP_ID}-p2p/hostname" 2>/dev/null || true)"
export APP_KNATUM_KNOTS_RPC_HIDDEN_SERVICE="$(cat "${EXPORTS_APP_DIR}/tor/app-${APP_ID}-rpc/hostname" 2>/dev/null || true)"
