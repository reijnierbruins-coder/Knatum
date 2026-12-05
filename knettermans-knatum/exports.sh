#!/usr/bin/env bash
# Knatum always runs its own isolated Knettermans Knots, DATUM Gateway, Tor and
# I2P services. It never mounts or modifies separately installed apps.

KNATUM_ENV_FILE="${EXPORTS_APP_DIR}/.knatum.env"
mkdir -p "${EXPORTS_APP_DIR}/data/knots" "${EXPORTS_APP_DIR}/data/datum/settings" "${EXPORTS_APP_DIR}/data/i2pd" "${EXPORTS_APP_DIR}/tor"
if [[ -f "${KNATUM_ENV_FILE}" ]]; then
  # shellcheck disable=SC1090
  . "${KNATUM_ENV_FILE}"
fi

if [[ -z "${APP_KNATUM_KNOTS_RPC_USER:-}" || -z "${APP_KNATUM_KNOTS_RPC_PASS:-}" ]]; then
  APP_KNATUM_KNOTS_RPC_USER="knatum"
  APP_KNATUM_KNOTS_RPC_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(36))')"
  umask 077
  TEMP_ENV="${KNATUM_ENV_FILE}.tmp.$$"
  {
    printf "export APP_KNATUM_KNOTS_RPC_USER='%s'\n" "${APP_KNATUM_KNOTS_RPC_USER}"
    printf "export APP_KNATUM_KNOTS_RPC_PASS='%s'\n" "${APP_KNATUM_KNOTS_RPC_PASS}"
  } > "${TEMP_ENV}"
  chmod 600 "${TEMP_ENV}"
  mv "${TEMP_ENV}" "${KNATUM_ENV_FILE}"
fi

export APP_KNATUM_MODE="bundled-standalone"
export APP_KNATUM_KNOTS_NODE_IP="10.21.21.70"
export APP_KNATUM_DATUM_IP="10.21.21.71"
export APP_KNATUM_WEB_IP="10.21.21.72"
export APP_KNATUM_TOR_IP="10.21.22.70"
export APP_KNATUM_I2P_IP="10.21.22.71"

# Keep container ports unchanged; publish separate host ports to avoid collisions.
export APP_KNATUM_KNOTS_P2P_PORT="18446"
export APP_KNATUM_KNOTS_RPC_PORT="18447"
export APP_KNATUM_KNOTS_P2P_HOST_PORT="19446"
export APP_KNATUM_KNOTS_RPC_HOST_PORT="19447"
export APP_KNATUM_KNOTS_P2P_WHITEBIND_PORT="19448"
export APP_KNATUM_KNOTS_TOR_PORT="18336"
export APP_KNATUM_KNOTS_ZMQ_RAWBLOCK_PORT="48352"
export APP_KNATUM_KNOTS_ZMQ_RAWTX_PORT="48353"
export APP_KNATUM_KNOTS_ZMQ_HASHBLOCK_PORT="48354"
export APP_KNATUM_KNOTS_ZMQ_SEQUENCE_PORT="48355"
export APP_KNATUM_KNOTS_ZMQ_HASHTX_PORT="48356"
export APP_KNATUM_DATUM_API_PORT="7153"
export APP_KNATUM_DATUM_STRATUM_PORT="24338"
export APP_KNATUM_DATUM_STRATUM_HOST_PORT="24338"
export APP_KNATUM_KNOTS_DATA_DIR="${EXPORTS_APP_DIR}/data/knots"
export APP_KNATUM_KNOTS_RPC_USER APP_KNATUM_KNOTS_RPC_PASS
export COMPOSE_PROFILES="bundled-knots,bundled-datum"

export APP_KNATUM_KNOTS_P2P_HIDDEN_SERVICE="$(cat "${EXPORTS_APP_DIR}/tor/app-${EXPORTS_APP_ID}-p2p/hostname" 2>/dev/null || true)"
export APP_KNATUM_KNOTS_RPC_HIDDEN_SERVICE="$(cat "${EXPORTS_APP_DIR}/tor/app-${EXPORTS_APP_ID}-rpc/hostname" 2>/dev/null || true)"
