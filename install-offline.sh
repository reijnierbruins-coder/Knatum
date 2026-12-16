#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
UMBREL_ROOT="${UMBREL_ROOT:-$HOME/umbrel}"
STORE_DIR="$UMBREL_ROOT/app-stores/knettermans"

if [[ ! -d "$UMBREL_ROOT" ]]; then
  echo "Umbrel directory not found at: $UMBREL_ROOT" >&2
  echo "Set UMBREL_ROOT to your umbrelOS data directory and run again." >&2
  exit 1
fi

for required in umbrel-app-store.yml knettermans-knots knettermans-datum knettermans-knatum "Knots Pictogram .jpg" "Datum Pictogram.jpg"; do
  if [[ ! -e "$HERE/$required" ]]; then
    echo "Required Store item is missing: $required" >&2
    exit 1
  fi
done

mkdir -p "$STORE_DIR"
cp "$HERE/umbrel-app-store.yml" "$STORE_DIR/"
for app in knettermans-knots knettermans-datum knettermans-knatum; do
  rm -rf "$STORE_DIR/$app"
  cp -a "$HERE/$app" "$STORE_DIR/"
done
cp "$HERE/Knots Pictogram .jpg" "$STORE_DIR/"
cp "$HERE/Datum Pictogram.jpg" "$STORE_DIR/"

echo "Store source files staged at: $STORE_DIR"
echo "This script does not load or build Docker images."
echo "Every referenced GHCR image must already exist and be publicly pullable."
