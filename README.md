# Knatum — Knettermans Bitcoin Umbrel workspace

Knatum provides one Umbrel entry point for its own isolated Knettermans BLAKE2b Bitcoin Knots node, Datum Gateway and browser watch-only wallet. It does not reuse, stop, or modify separately installed Knettermans apps.

The Wallet Generator is intentionally not included in this release. The browser wallet is watch-only. Signing remains on the separate Android Knettermans Offline Signer; the signer panel is a handoff guide, not an embedded browser signer.

## App package

The Umbrel app is in [knettermans-knatum/](knettermans-knatum/README.md), at the repository root beside umbrel-app-store.yml, as required by the Umbrel community app-store layout. Its Compose stack always runs Knatum-owned Knots, Datum, Tor and I2P services.

The dashboard uses the original Knettermans Knots and Datum pictograms and the original Android Watch-Only Wallet and Offline Signer logos.

## Wallet safety

The browser accepts only a BIP84 account xpub and master fingerprint. It does not accept a mnemonic, passphrase, xprv or private key. It scans the UTXO set through Knatum's own authenticated Knots RPC and prepares PSBTs with unified SIGHASH_ALL 0x21, and hands the unsigned PSBT to the Android Offline Signer. Knots validates and finalizes the signed PSBT before a separate broadcast confirmation.

Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Existing node safety

Knatum runs an isolated node and uses only its own app-data directory. Separately installed Knots and Datum apps remain untouched and are not reused.

See [node selection and data-safety details](knettermans-knatum/README.md#node-and-gateway-selection). The optional migration script is only for a deliberate move to Knatum's own node data directory; it is not required for normal reuse.

## Build and install status

A validation and multi-architecture web-image workflow is in [.github/workflows/knatum-build.yml](.github/workflows/knatum-build.yml). Pull requests from this repository build and smoke-test the candidate image; pushes to main publish the version in the app manifest.

The repository is public. After this change is merged to main, add https://github.com/reijnierbruins-coder/Knatum as a community app store in Umbrel. The GHCR images must also be publicly readable by the Umbrel host.

See [the current build status](knatum/BUILD-STATUS.md) for what has and has not been tested. A passing CI build does not replace regtest transaction testing or a live-node validation.
