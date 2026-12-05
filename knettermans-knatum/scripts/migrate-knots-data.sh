#!/usr/bin/env bash
set -euo pipefail
SOURCE="${SOURCE:-$HOME/umbrel/app-data/knettermans-knots/data}"
DEST="${DEST:-$HOME/umbrel/app-data/knettermans-knatum/data/knots}"
OLD_DATUM_CONFIG="${OLD_DATUM_CONFIG:-$HOME/umbrel/app-data/knettermans-datum/data/settings/datum_gateway_config.json}"
NEW_DATUM_CONFIG="${NEW_DATUM_CONFIG:-$HOME/umbrel/app-data/knettermans-knatum/data/datum/settings/datum_gateway_config.json}"
if [[ "${STOPPED:-}" != "YES" ]]; then
  echo "Stop the old Knettermans Knots and Datum apps first, then rerun with STOPPED=YES." >&2
  exit 1
fi
if [[ "$(id -u)" != "0" && "$(id -u)" != "1000" ]]; then
  echo "Run as the Umbrel app-data owner (UID 1000) or root so Knots can read the copied chain." >&2
  exit 1
fi
if [[ ! -d "$SOURCE" ]]; then echo "Source data directory not found: $SOURCE" >&2; exit 1; fi
SOURCE_REAL="$(realpath "$SOURCE")"
DEST_REAL="$(realpath -m "$DEST")"
if [[ "$SOURCE_REAL" == "$DEST_REAL" || "$DEST_REAL" == "$SOURCE_REAL/"* ]]; then
  echo "Source and destination overlap; refusing to copy a directory into itself." >&2
  exit 1
fi
command -v rsync >/dev/null || { echo "rsync is required." >&2; exit 1; }
mkdir -p "$DEST"
if find "$DEST" -mindepth 1 -maxdepth 1 -print -quit | grep -q .; then
  echo "Destination is not empty: $DEST" >&2
  echo "Refusing to overwrite any existing Knatum data." >&2
  exit 1
fi
echo "Copying Knots data from $SOURCE to $DEST"
rsync -aHAX --no-owner --no-group --info=progress2 "$SOURCE/" "$DEST/"
if [[ "$(id -u)" == "0" ]]; then chown -R 1000:1000 "$DEST"; fi
if [[ -f "$OLD_DATUM_CONFIG" && ! -e "$NEW_DATUM_CONFIG" ]]; then
  mkdir -p "$(dirname "$NEW_DATUM_CONFIG")"
  cp -p "$OLD_DATUM_CONFIG" "$NEW_DATUM_CONFIG"
fi
echo "Copy complete. Original source directories were not changed."
echo "Start Knatum and verify the existing chain height before uninstalling anything."
