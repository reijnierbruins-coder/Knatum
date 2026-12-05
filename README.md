# Knatum — Knettermans Bitcoin Umbrel app

Knatum combines the Knettermans BLAKE2b Bitcoin Knots node, Knettermans Datum Gateway, a browser watch-only wallet and an offline-signing handoff to the Android Knettermans Offline Signer in one Umbrel app.

The Wallet Generator is intentionally not included in this release.

## App package

The Umbrel app is in [`apps/knettermans-knatum/`](knettermans-knatum/README.md). It contains one app manifest and one Compose stack for the node, gateway, Tor, i2pd and web workspace.

The dashboard uses the original Knettermans Knots and Datum pictograms and the original Android Watch-Only Wallet and Offline Signer logos.

## Wallet safety

The browser accepts only a BIP84 account xpub and master fingerprint. It does not accept a mnemonic, passphrase, xprv or private key. It scans through a private Electrum server, prepares PSBTs with unified SIGHASH_ALL `0x21`, and hands the unsigned PSBT to the Android Offline Signer. Knots validates and finalizes the signed PSBT before a separate broadcast confirmation.

Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Existing node migration

Use [the migration procedure](apps/knettermans-knatum/README.md#existing-node-migration) to copy the existing Knots data directory and Datum configuration into Knatum's app-data directory. The script is copy-only and refuses to overwrite a non-empty destination. Back up first, stop both old apps, and keep the original app-data directories until the new stack is verified.

## Build and install status

Development branch: `knatum/standalone-build`

A validation and multi-architecture web-image workflow is in [`.github/workflows/knatum-build.yml`](.github/workflows/knatum-build.yml). The workflow must pass and the GHCR web image must be published before installation. The existing Knots and Datum images are Knettermans-owned GHCR images.

The repository is currently private and this branch is not the default branch. For the standard Umbrel community-store flow, Umbrel must be able to fetch the repository and image packages. Merge to the default branch and make the store repository/packages publicly readable, or configure a supported private-store access method.

See [the current build status](knatum/BUILD-STATUS.md) for what has and has not been tested. This branch is not yet a verified production release.
