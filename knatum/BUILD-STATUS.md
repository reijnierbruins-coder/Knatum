# Knatum — development build status

## Repository and Store

- Development repository: `reijnierbruins-coder/Knatum`
- Development Store URL: https://github.com/reijnierbruins-coder/Knatum
- Future publication repository: `knettermangh/umbrel`
- Store ID: `knettermans`
- App folders: `knettermans-knots`, `knettermans-datum`, and `knettermans-knatum`, all at the repository root.

The development manifests and pictograms point to this repository. The destination repository is not used by the development Store.

## Current Knatum release candidate

- Manifest version: `0.1.38`
- Web image: `ghcr.io/reijnierbruins-coder/knatum:0.1.38`
- Bundled Knots image: `ghcr.io/reijnierbruins-coder/knatum-knots:0.1.38`
- Knatum runs its own Knots, Datum, Tor and I2P services; it does not depend on separately installed Knettermans apps.
- The startup repair helper creates a missing or malformed Tor control credential file safely on both install and start, preserving an existing valid secret.

## Current PR change

PR #53 is the working change for the upgrade-safe Tor credential fix and development Store reference corrections. It is not merged. Its latest workflow result must be checked before treating the code as validated.

The regression test `knettermans-knatum/tests/test-tor-control-env.sh` covers first creation, preservation across restarts, malformed-file recovery and file permissions.

## Image publishing limitation

The current Knatum workflow builds the Knatum web and bundled Knots images. It does not build the separate standalone `knettermans-knots` and `knettermans-datum` images.

The standalone Knots app and the Datum service inside Knatum require the matching images. Before those installs can succeed, these packages must be published under the development GHCR owner with the exact tags referenced by Compose:

- `ghcr.io/reijnierbruins-coder/knettermans-knots:29.5.1.1`
- `ghcr.io/reijnierbruins-coder/knettermans-datum:1.1.3.1`

Their availability has not been verified here. Changing a Compose reference does not create or publish an image.

## Validation and live testing

A passing GitHub Actions run validates only the repository checks, test suite and image builds actually included in the workflow. It does not prove the standalone image tags exist, that a live Umbrel host can install the Store, or that a live node syncs and mines correctly.

Still requires live verification on Umbrel:

- Install/update of each app from the development Store.
- Knatum startup recovery on an installation missing `tor-control.env`.
- Knots RPC connectivity and node synchronization.
- Datum status, configuration save/restart and miner connectivity.
- Watch-only wallet address discovery, balances and transaction history.
- Android offline signer PSBT round trip and regtest broadcast.

## Final publication

Only after development is accepted, transfer the ZIP contents to the root of `knettermangh/umbrel`, switch manifest/pictogram and image references to the destination owner, and publish all matching image tags there. Do not point the development Store at the destination repository during testing.
