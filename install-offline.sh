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

if [[ -f "$HERE/images.tar.gz" ]]; then
  echo "Loading Knettermans Knots and Datum images..."
  gzip -dc "$HERE/images.tar.gz" | docker load
else
  echo "images.tar.gz is missing; this is a source-only bundle." >&2
  exit 1
fi

mkdir -p "$STORE_DIR"
cp "$HERE/umbrel-app-store.yml" "$STORE_DIR/"
cp -a "$HERE/knettermans-knots" "$STORE_DIR/"
cp -a "$HERE/knettermans-datum" "$STORE_DIR/"

echo
echo "Knettermans store files staged at: $STORE_DIR"
echo "The matching Docker images have been loaded."
echo "If your umbrelOS version does not automatically list a locally staged store,"
echo "add https://github.com/reijnierbruins-coder/umbrel under Community App Stores."
