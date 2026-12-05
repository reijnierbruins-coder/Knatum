#!/usr/bin/env bash
set -euo pipefail

# Run on the Umbrel host after stopping the old Knettermans Knots app and before
# starting Knatum. This copies; it never deletes or edits the source directory.
SOURCE="${SOURCE:-$HOME/umbrel/app-data/knettermans-knots/data}"
DEST="${DEST:-$HOME/umbrel/app-data/knettermans-knatum/data/knots}"
OLD_DATUM_CONFIG="${OLD_DATUM_CONFIG:-$HOME/umbrel/app-data/knettermans-datum/data/settings/datum_gateway_config.json}"
NEW_DATUM_CONFIG="${NEW_DATUM_CONFIG:-$HOME/umbrel/app-data/knettermans-knatum/data/datum/settings/datum_gateway_config.json}"

if [[ "${STOPPED:-}" != "YES" ]]; then
  echo "Stop the old Knettermans Knots and Datum apps first, then rerun with STOPPED=YES." >&2
  exit 1
fi
if [[ ! -d "$SOURCE" ]]; then
  echo "Source data directory not found: $SOURCE" >&2
  echo "Set SOURCE to the old Knettermans Knots app's data directory." >&2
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
rsync -aHAX --numeric-ids --info=progress2 "$SOURCE/" "$DEST/"

# Preserve the old Datum dashboard settings if they exist; the pre-start hook
# rewrites only the node RPC fields and leaves all other settings intact.
if [[ -f "$OLD_DATUM_CONFIG" && ! -e "$NEW_DATUM_CONFIG" ]]; then
  mkdir -p "$(dirname "$NEW_DATUM_CONFIG")"
  cp -p "$OLD_DATUM_CONFIG" "$NEW_DATUM_CONFIG"
fi

echo "Copy complete. The original source directories were not changed."
echo "Start Knatum and verify the existing chain height before uninstalling anything."
