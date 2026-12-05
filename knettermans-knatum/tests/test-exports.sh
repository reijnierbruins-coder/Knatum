#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEST_ROOT="$(mktemp -d)"
trap 'rm -rf "${TEST_ROOT}"' EXIT

run_exports() {
  local root="$1"
  (
    export UMBREL_ROOT="${root}"
    export EXPORTS_APP_DIR="${root}/app-data/knettermans-knatum"
    export EXPORTS_APP_ID="knettermans-knatum"
    mkdir -p "${EXPORTS_APP_DIR}"
    # shellcheck disable=SC1090
    source "${REPO_ROOT}/knettermans-knatum/exports.sh"
    printf '%s\n' "${APP_KNATUM_MODE}|${COMPOSE_PROFILES}|${APP_KNATUM_KNOTS_NODE_IP}|${APP_KNATUM_DATUM_IP}|${APP_KNATUM_DATUM_STRATUM_PORT}|${APP_KNATUM_KNOTS_DATA_DIR}"
  )
}

# Existing Knettermans node + PaulsCode Datum: reuse the node and run only
# Knatum's Datum service. This mirrors the mixed installation case.
MIXED_ROOT="${TEST_ROOT}/mixed"
mkdir -p "${MIXED_ROOT}/app-data/knettermans-knots/data" \
         "${MIXED_ROOT}/app-data/paulscode-knots-blake2b/data" \
         "${MIXED_ROOT}/app-data/paulscode-datum-blake2b"
cat > "${MIXED_ROOT}/app-data/knettermans-knots/.env" <<'ENV'
export APP_KNETTERMANS_KNOTS_RPC_USER='existing-user'
export APP_KNETTERMANS_KNOTS_RPC_PASS='existing-pass'
ENV
MIXED_RESULT="$(run_exports "${MIXED_ROOT}")"
[[ "${MIXED_RESULT}" == *"existing-knettermans|bundled-datum|10.21.21.64|10.21.21.71|23338|"* ]]
[[ "${MIXED_RESULT}" == *"/app-data/knettermans-knots/data" ]]

# Existing Knettermans node + Datum pair: run only the web workspace.
PAIR_ROOT="${TEST_ROOT}/pair"
mkdir -p "${PAIR_ROOT}/app-data/knettermans-knots/data" \
         "${PAIR_ROOT}/app-data/knettermans-datum"
cat > "${PAIR_ROOT}/app-data/knettermans-knots/.env" <<'ENV'
export APP_KNETTERMANS_KNOTS_RPC_USER='existing-user'
export APP_KNETTERMANS_KNOTS_RPC_PASS='existing-pass'
ENV
PAIR_RESULT="$(run_exports "${PAIR_ROOT}")"
[[ "${PAIR_RESULT}" == *"existing-knettermans||10.21.21.64|10.21.21.65|23338|"* ]]

# Existing PaulsCode node + Datum pair: reuse both without binding host ports.
PAUL_ROOT="${TEST_ROOT}/paul"
mkdir -p "${PAUL_ROOT}/app-data/paulscode-knots-blake2b/data" \
         "${PAUL_ROOT}/app-data/paulscode-datum-blake2b"
cat > "${PAUL_ROOT}/app-data/paulscode-knots-blake2b/.env" <<'ENV'
export APP_KNOTS_BLAKE2B_RPC_USER='existing-user'
export APP_KNOTS_BLAKE2B_RPC_PASS='existing-pass'
ENV
PAUL_RESULT="$(run_exports "${PAUL_ROOT}")"
[[ "${PAUL_RESULT}" == *"existing-paulscode||10.21.21.62|10.21.21.63|23336|"* ]]

# Clean Umbrel: enable the self-contained stack and create its private RPC pair.
CLEAN_ROOT="${TEST_ROOT}/clean"
mkdir -p "${CLEAN_ROOT}/app-data/knettermans-knatum"
CLEAN_RESULT="$(run_exports "${CLEAN_ROOT}")"
[[ "${CLEAN_RESULT}" == *"bundled|bundled-knots,bundled-datum|10.21.21.70|10.21.21.71|23338|"* ]]
[[ -s "${CLEAN_ROOT}/app-data/knettermans-knatum/.knatum.env" ]]
[[ "$(stat -c '%a' "${CLEAN_ROOT}/app-data/knettermans-knatum/.knatum.env")" == "600" ]]

echo "Knatum profile selection tests passed."
