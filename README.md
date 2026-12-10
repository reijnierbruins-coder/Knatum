# Knatum — Knettermans Bitcoin Umbrel workspace

Knatum opens directly into the original Knettermans Knots dashboard, with a compact top navigation for Datum, Watch-only Wallet and Offline Signer. It runs its own isolated BLAKE2b Knots node, Datum Gateway, Tor and I2P services; separately installed Knettermans apps and their data are left untouched.

The Wallet Generator is intentionally not included in this release. The browser wallet is watch-only. Signing remains on the separate Android Knettermans Offline Signer; the signer panel is a handoff guide, not an embedded browser signer.

## App package

The Umbrel app is in [knettermans-knatum/](knettermans-knatum/README.md), at the repository root beside umbrel-app-store.yml, as required by the Umbrel community app-store layout. The Umbrel app proxy connects to a transparent Knatum gateway. The gateway proxies the original Knots dashboard at the root URL and injects only the navigation bar; it does not place the dashboard in an iframe. Datum opens as a separate integrated dashboard view, while the wallet and signer handoff remain in the Knatum workspace.

The dashboard uses the original Knettermans Knots and Datum pictograms and the original Android Watch-Only Wallet and Offline Signer logos.

## Wallet safety

The browser accepts only a BIP84 account xpub and master fingerprint. It does not accept a mnemonic, passphrase, xprv or private key. It scans the UTXO set through Knatum's own authenticated Knots RPC and prepares PSBTs with unified SIGHASH_ALL 0x21, and hands the unsigned PSBT to the Android Offline Signer. Knots validates and finalizes the signed PSBT before a separate broadcast confirmation.

Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Existing node safety

Knatum runs an isolated node and uses only its own app-data directory. Separately installed Knots and Datum apps remain untouched and are not reused.

See [service and data-safety details](knettermans-knatum/README.md#service-layout-and-startup). Knatum uses its own node data directory and does not reuse the separate node app.

## Build and install status

A validation and multi-architecture web-image workflow is in [.github/workflows/knatum-build.yml](.github/workflows/knatum-build.yml). Pull requests from this repository build and smoke-test the candidate image; pushes to main publish the version in the app manifest.

The development/source repository is https://github.com/reijnierbruins-coder/Knatum. The intended canonical Knettermans Umbrel app-store location for the complete public store is https://github.com/knettermangh/umbrel. When this repository is later copied or mirrored to that account, use `github.com/knettermangh/umbrel` as the community app-store URL in Umbrel. Until that copy/mirror is made, the store contents in this repository remain available from the reijnierbruins-coder/Knatum repository. The GHCR images must also be publicly readable by the Umbrel host.

See [the current build status](knatum/BUILD-STATUS.md) for what has and has not been tested. A passing CI build does not replace regtest transaction testing or a live-node validation.
