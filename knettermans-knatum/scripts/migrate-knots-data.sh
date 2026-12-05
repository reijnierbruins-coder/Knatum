#!/usr/bin/env bash
set -euo pipefail

# Run on the Umbrel host after stopping the old Knettermans Knots app and before
# starting Knatum. This copies; it never deletes or edits the source directory.
SOURCE="${SOURCE:-$HOME/umbrel/app-data/knettermans-knots/data}"
DEST="${DEST:-$HOME/umbrel/app-data/knettermans-knatum/data/knots}"

if [[ ! -d "$SOURCE" ]]; then
  echo "Source data directory not found: $SOURCE" >&2
  echo "Set SOURCE to the old Knettermans Knots app's data directory." >&2
  exit 1
fi
mkdir -p "$DEST"
if find "$DEST" -mindepth 1 -maxdepth 1 -print -quit | grep -q .; then
  echo "Destination is not empty: $DEST" >&2
  echo "Refusing to overwrite any existing Knatum data." >&2
  exit 1
fi
if pgrep -af 'bitcoind|knots' | grep -v 'grep' >/dev/null; then
  echo "A node process appears to be running. Stop both old and new Knots containers first." >&2
  exit 1
fi
command -v rsync >/dev/null || { echo "rsync is required." >&2; exit 1; }

echo "Copying the existing chain data from:"
echo "  $SOURCE"
echo "to:"
echo "  $DEST"
rsync -aHAX --numeric-ids --info=progress2 "$SOURCE/" "$DEST/"
echo "Copy complete. The original source directory was not changed."
echo "Start Knatum and verify the node opens the existing chain before uninstalling anything."
