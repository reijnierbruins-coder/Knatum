#!/usr/bin/env bash
# Sourced by Umbrel's app-script. Select an existing BLAKE2b node when present;
# otherwise run the self-contained Knatum node. Never mount or modify another
# app's data except for a read-only cookie mount in the web service.

KNATUM_ROOT="${UMBREL_ROOT:-/home/umbrel/umbrel}/app-data"
KNATUM_PROFILES=()

# Default addresses and ports for a completely self-contained installation.
export APP_KNATUM_MODE="bundled"
export APP_KNATUM_KNOTS_NODE_IP="10.21.21.70"
export APP_KNATUM_DATUM_IP="10.21.21.71"
export APP_KNATUM_WEB_IP="10.21.21.72"
export APP_KNATUM_TOR_IP="10.21.22.70"
export APP_KNATUM_I2P_IP="10.21.22.71"
export APP_KNATUM_KNOTS_P2P_PORT="18446"
export APP_KNATUM_KNOTS_RPC_PORT="18447"
export APP_KNATUM_KNOTS_P2P_WHITEBIND_PORT="18448"
export APP_KNATUM_KNOTS_TOR_PORT="18336"
export APP_KNATUM_KNOTS_ZMQ_RAWBLOCK_PORT="48352"
export APP_KNATUM_KNOTS_ZMQ_RAWTX_PORT="48353"
export APP_KNATUM_KNOTS_ZMQ_HASHBLOCK_PORT="48354"
export APP_KNATUM_KNOTS_ZMQ_SEQUENCE_PORT="48355"
export APP_KNATUM_KNOTS_ZMQ_HASHTX_PORT="48356"
export APP_KNATUM_DATUM_STRATUM_PORT="23338"
export APP_KNATUM_KNOTS_DATA_DIR="${EXPORTS_APP_DIR}/data/knots"

# Prefer the user's existing Knettermans node. Its host ports are already in
# use, so Knatum must not start a second Knots, Tor or I2P stack on this machine.
KNET_KNOTS_APP="${KNATUM_ROOT}/knettermans-knots"
KNET_DATUM_APP="${KNATUM_ROOT}/knettermans-datum"
PAUL_KNOTS_APP="${KNATUM_ROOT}/paulscode-knots-blake2b"
PAUL_DATUM_APP="${KNATUM_ROOT}/paulscode-datum-blake2b"

if [[ -d "${KNET_KNOTS_APP}/data" ]]; then
  export APP_KNATUM_MODE="existing-knettermans"
  export APP_KNATUM_KNOTS_NODE_IP="10.21.21.64"
  export APP_KNATUM_KNOTS_RPC_PORT="18447"
  export APP_KNATUM_KNOTS_DATA_DIR="${KNET_KNOTS_APP}/data"

  # The existing node creates this file in its app-data root. It contains only
  # the node's RPC login and is read here to configure a bundled gateway, if needed.
  if [[ -f "${KNET_KNOTS_APP}/.env" ]]; then
    . "${KNET_KNOTS_APP}/.env"
  fi
  export APP_KNATUM_KNOTS_RPC_USER="${APP_KNETTERMANS_KNOTS_RPC_USER:-}"
  export APP_KNATUM_KNOTS_RPC_PASS="${APP_KNETTERMANS_KNOTS_RPC_PASS:-}"

  if [[ -d "${KNET_DATUM_APP}" ]]; then
    export APP_KNATUM_DATUM_IP="10.21.21.65"
    export APP_KNATUM_DATUM_STRATUM_PORT="23338"
  else
    # Keep Datum in Knatum, but do not start a duplicate Knots node.
    if [[ -n "${APP_KNATUM_KNOTS_RPC_USER}" && -n "${APP_KNATUM_KNOTS_RPC_PASS}" ]]; then
      KNATUM_PROFILES+=("bundled-datum")
    else
      echo "Knatum: existing Knettermans Knots found, but its saved RPC credentials are unavailable; not starting a second node or an unconfigured Datum gateway."
    fi
  fi

elif [[ -d "${PAUL_KNOTS_APP}/data" ]]; then
  # Compatibility with the installed PaulsCode BLAKE2b node pair. The node's
  # data and cookie are mounted read-only; its services are never restarted.
  export APP_KNATUM_MODE="existing-paulscode"
  export APP_KNATUM_KNOTS_NODE_IP="10.21.21.62"
  export APP_KNATUM_KNOTS_RPC_PORT="18443"
  export APP_KNATUM_KNOTS_DATA_DIR="${PAUL_KNOTS_APP}/data"
  if [[ -f "${PAUL_KNOTS_APP}/.env" ]]; then
    . "${PAUL_KNOTS_APP}/.env"
  fi
  export APP_KNATUM_KNOTS_RPC_USER="${APP_KNOTS_BLAKE2B_RPC_USER:-}"
  export APP_KNATUM_KNOTS_RPC_PASS="${APP_KNOTS_BLAKE2B_RPC_PASS:-}"

  if [[ -d "${PAUL_DATUM_APP}" ]]; then
    export APP_KNATUM_DATUM_IP="10.21.21.63"
    export APP_KNATUM_DATUM_STRATUM_PORT="23336"
  elif [[ -n "${APP_KNATUM_KNOTS_RPC_USER}" && -n "${APP_KNATUM_KNOTS_RPC_PASS}" ]]; then
    KNATUM_PROFILES+=("bundled-datum")
  else
    echo "Knatum: existing BLAKE2b Knots found, but its saved RPC credentials are unavailable; not starting a second node or an unconfigured Datum gateway."
  fi

else
  # No compatible node is installed: start Knatum's own node, Tor, I2P and Datum.
  KNATUM_PROFILES+=("bundled-knots" "bundled-datum")
  KNATUM_ENV_FILE="${EXPORTS_APP_DIR}/.knatum.env"
  if [[ -f "${KNATUM_ENV_FILE}" ]]; then
    . "${KNATUM_ENV_FILE}"
  fi
  if [[ -z "${APP_KNATUM_KNOTS_RPC_USER:-}" || -z "${APP_KNATUM_KNOTS_RPC_PASS:-}" ]]; then
    APP_KNATUM_KNOTS_RPC_USER="knatum"
    APP_KNATUM_KNOTS_RPC_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(36))')"
    umask 077
    {
      printf "export APP_KNATUM_KNOTS_RPC_USER='%s'\n" "$APP_KNATUM_KNOTS_RPC_USER"
      printf "export APP_KNATUM_KNOTS_RPC_PASS='%s'\n" "$APP_KNATUM_KNOTS_RPC_PASS"
    } > "${KNATUM_ENV_FILE}"
  fi
  export APP_KNATUM_KNOTS_RPC_USER APP_KNATUM_KNOTS_RPC_PASS
fi

export COMPOSE_PROFILES="$(IFS=,; printf '%s' "${KNATUM_PROFILES[*]}")"
export APP_KNATUM_KNOTS_DATA_DIR
export APP_KNATUM_KNOTS_RPC_USER="${APP_KNATUM_KNOTS_RPC_USER:-}"
export APP_KNATUM_KNOTS_RPC_PASS="${APP_KNATUM_KNOTS_RPC_PASS:-}"

# The web container always reads the selected node's cookie, never its credentials.
# In bundled mode, expose the Tor hostnames once the local Tor service has created them.
export APP_KNATUM_KNOTS_P2P_HIDDEN_SERVICE="$(cat "${EXPORTS_APP_DIR}/tor/app-${EXPORTS_APP_ID}-p2p/hostname" 2>/dev/null || true)"
export APP_KNATUM_KNOTS_RPC_HIDDEN_SERVICE="$(cat "${EXPORTS_APP_DIR}/tor/app-${EXPORTS_APP_ID}-rpc/hostname" 2>/dev/null || true)"
