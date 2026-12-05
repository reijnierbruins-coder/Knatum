# Knatum — Knettermans Bitcoin Umbrel workspace

Knatum provides one Umbrel entry point for the Knettermans BLAKE2b Bitcoin Knots node, Datum Gateway and browser watch-only wallet. It detects compatible BLAKE2b node/gateway apps already installed on Umbrel and reuses them instead of starting duplicate services. If no compatible node is found, it starts its own Knots, Tor, I2P and Datum services.

The Wallet Generator is intentionally not included in this release. The browser wallet is watch-only. Signing remains on the separate Android Knettermans Offline Signer; the signer panel is a handoff guide, not an embedded browser signer.

## App package

The Umbrel app is in [knettermans-knatum/](knettermans-knatum/README.md), at the repository root beside umbrel-app-store.yml, as required by the Umbrel community app-store layout. Its Compose profiles select bundled services only when a compatible installed node is not detected.

The dashboard uses the original Knettermans Knots and Datum pictograms and the original Android Watch-Only Wallet and Offline Signer logos.

## Wallet safety

The browser accepts only a BIP84 account xpub and master fingerprint. It does not accept a mnemonic, passphrase, xprv or private key. It scans through a private Electrum server, prepares PSBTs with unified SIGHASH_ALL 0x21, and hands the unsigned PSBT to the Android Offline Signer. Knots validates and finalizes the signed PSBT before a separate broadcast confirmation.

Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Existing node safety

When a compatible existing BLAKE2b node is detected, Knatum mounts its data directory read-only into the web workspace to read the RPC cookie. It does not stop, restart, copy, migrate, chown or delete the existing node's data. If an existing node is installed but stopped, start it from Umbrel; Knatum does not start a duplicate node.

See [node selection and data-safety details](knettermans-knatum/README.md#node-and-gateway-selection). The optional migration script is only for a deliberate move to Knatum's own node data directory; it is not required for normal reuse.

## Build and install status

A validation and multi-architecture web-image workflow is in [.github/workflows/knatum-build.yml](.github/workflows/knatum-build.yml). Pull requests from this repository build and smoke-test the candidate image; pushes to main publish the stable 0.1.2 tag.

The repository is public. After this change is merged to main, add https://github.com/reijnierbruins-coder/Knatum as a community app store in Umbrel. The GHCR images must also be publicly readable by the Umbrel host.

See [the current build status](knatum/BUILD-STATUS.md) for what has and has not been tested. A passing CI build does not replace regtest transaction testing or a live-node validation.
