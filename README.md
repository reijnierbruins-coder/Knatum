# Knatum — Knettermans Bitcoin Umbrel app

Knatum combines the Knettermans BLAKE2b Bitcoin Knots node, Knettermans Datum Gateway, a browser watch-only wallet and an offline-signing handoff to the Android Knettermans Offline Signer in one Umbrel app.

The Wallet Generator is intentionally not included in this release.

## App package

The Umbrel app is in [`knettermans-knatum/`](knettermans-knatum/README.md), at the repository root beside `umbrel-app-store.yml`, as required by the Umbrel community app-store layout. It contains one app manifest and one Compose stack for the node, gateway, Tor, i2pd and web workspace.

The dashboard uses the original Knettermans Knots and Datum pictograms and the original Android Watch-Only Wallet and Offline Signer logos.

## Wallet safety

The browser accepts only a BIP84 account xpub and master fingerprint. It does not accept a mnemonic, passphrase, xprv or private key. It scans through a private Electrum server, prepares PSBTs with unified SIGHASH_ALL `0x21`, and hands the unsigned PSBT to the Android Offline Signer. Knots validates and finalizes the signed PSBT before a separate broadcast confirmation.

Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Existing node migration

Use [the migration procedure](knettermans-knatum/README.md#existing-node-migration) to copy the existing Knots data directory and Datum configuration into Knatum's app-data directory. The script is copy-only and refuses to overwrite a non-empty destination. Back up first, stop both old apps, and keep the original app-data directories until the new stack is verified.

## Build and install status

A validation and multi-architecture web-image workflow is in [`.github/workflows/knatum-build.yml`](.github/workflows/knatum-build.yml). Pull requests from this repository build and smoke-test the candidate image; pushes to `main` also publish the stable `0.1.0` tag.

The repository is public. After this change is merged to `main`, add `https://github.com/reijnierbruins-coder/Knatum` as a community app store in Umbrel. The GHCR images must also be publicly readable by the Umbrel host.

See [the current build status](knatum/BUILD-STATUS.md) for what has and has not been tested. A passing CI build does not replace regtest transaction testing or a live-node migration rehearsal.
