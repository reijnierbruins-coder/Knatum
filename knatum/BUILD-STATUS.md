# Knatum integration — current verified repository state

Branch: `knatum/standalone-build`

This branch contains a substantial integration implementation. It is not yet a tested installable release.

## What is in the branch

### Single Umbrel app package

The new app is `apps/knettermans-knatum/`. It defines one Umbrel app with:
- Knettermans Bitcoin Knots node image.
- Knettermans Datum Gateway image.
- Tor and i2pd services.
- Knatum web workspace behind the Umbrel app proxy.
- Knots and Datum dashboards reverse-proxied through the web service so they are not exposed as separate unauthenticated dashboard ports.
- Original Knettermans Knots and Datum pictograms and the original Android Watch-Only Wallet and Offline Signer logos are bundled in the web image.
- Knots RPC on the established LAN port 18447, P2P on 18446 and Datum Stratum on 23338, preserving the existing Knettermans port plan.

The current app uses new internal container IPs (Knots .70, Datum .71, web .72) to avoid colliding with the old app containers. Stop the old Knots and Datum apps before starting Knatum.

### Existing data migration

`apps/knettermans-knatum/scripts/migrate-knots-data.sh` copies the existing Knots `data/` directory into Knatum's `data/knots/` and carries over the old Datum settings file when the destination does not exist. It refuses to overwrite a non-empty destination and requires the operator to set `STOPPED=YES`.

The migration script has not been run against the user's live node. Back up the data first. Keep the old app-data directories and old RPC credentials until the new node has been verified. Do not run two Knots processes against one data directory.

### Watch-only wallet and offline signing handoff

The web workspace in `knatum-web/` implements:
- BIP84 account xpub and master-fingerprint import; it never asks for a seed phrase, passphrase, xprv or private key.
- Private LAN/Tailscale Electrum JSON-RPC scanning with a 75-address gap limit on receive and change branches.
- Transaction history identifiers and UTXO display/selection.
- Previous-transaction/output checks, coinbase maturity checks (6,480 before height 979920; 25,920 from height 979920), BIP32 derivation metadata and RBF sequence.
- PSBT creation with unified SIGHASH_ALL `0x21` on every input.
- File-based handoff to the Android Knettermans Offline Signer.
- Signed-PSBT checks for the imported fingerprint, BIP84 path, derived public key, input script and `0x21` signature marker.
- Knots `finalizepsbt` and `testmempoolaccept` before the separate, explicit broadcast action.

This is a browser port of the watch-only workflow, not a byte-for-byte embedding of the Android app. The Android Signer remains the offline signing device; it is not embedded as a browser signer. The Wallet Generator is intentionally deferred at the user's request.

### Image ownership and source mirroring

The Compose package references Knettermans-owned GHCR images:
- `ghcr.io/reijnierbruins-coder/knettermans-knots:29.5.1.1`
- `ghcr.io/reijnierbruins-coder/knettermans-datum:1.1.3.1`
- `ghcr.io/reijnierbruins-coder/knatum:0.1.0` (new web image; not yet confirmed built/published).

The Knots and Datum images are separate Knettermans-owned images, not a single combined Docker image. The source pin metadata and build patch scripts remain in the uploaded app-store snapshot. The complete upstream Knots/Datum source trees and all transitive source dependencies have not yet been vendored into this repository; therefore a fully self-contained source mirror/reproducible rebuild is still outstanding.

## Validation still required

The GitHub Actions run for commit `9868beda14cd7cf5dbb231752f54c429762525d2` completed successfully: manifest/Compose validation, two server-security tests, browser bundle build, and the Docker build/push for `linux/amd64` passed. This published the Knatum web image tags `0.1.0` and that commit SHA to GHCR. The workflow was subsequently expanded back to `linux/amd64,linux/arm64` and gained a container smoke test; the current branch-head run is still in progress.

No Umbrel installation, live Electrum scan, Android PSBT round trip, regtest broadcast or live-node migration test has been verified from this branch.

The workflow `.github/workflows/knatum-build.yml` validates app metadata/Compose, tests server-side address allowlisting, builds the browser bundle and publishes web images to GHCR. One successful `linux/amd64` image publication is verified; the current multi-architecture build and container smoke test remain to be confirmed.

Before treating this as installable:
1. Re-run GitHub Actions against the current branch head after the latest store-layout, manifest-port and migration-script changes.
2. Confirm the GHCR web image and the existing Knots and Datum packages are readable by Umbrel.
3. Test dashboard reverse-proxy routes and node RPC access.
4. Test Electrum scan, address derivation, PSBT creation, Android offline signing, Knots finalization and broadcast on regtest.
5. Test migration using a copy of the user's existing pruned chain directory; verify it opens without a full resync.
6. Only then plan the live cutover. Keep rollback data and the old app directories until the new app is stable.

## Store access

The repository is currently private and the new app is on a non-default branch. A normal Umbrel community-store install needs Umbrel to be able to fetch the store repository and image packages. The branch must be merged to the default branch and the repository made publicly readable, or a supported private-store access method must be arranged. No repository visibility change or merge to `main` has been made.

This status file is intentionally conservative: the code is staged, but it is not a claim of a completed or production-ready release.
