# Knettermans Umbrel App Store

This repository is the source for the complete Knettermans community app store. Its intended public Umbrel Store URL is **https://github.com/knettermangh/umbrel**.

## Apps

All three apps are installed separately from the same store:

- **Knettermans Knots** (`knettermans-knots`) — standalone BLAKE2b Knots node.
- **Knettermans Datum** (`knettermans-datum`) — DATUM Gateway for Sia-style ASIC miners; depends on Knettermans Knots.
- **Knatum** (`knettermans-knatum`) — integrated Knots, Datum, watch-only wallet and signer handoff workspace.

Each app directory is at the repository root beside `umbrel-app-store.yml`, as required by Umbrel community stores.

## Important image publishing note

The existing Knots and Datum app manifests continue to use their currently published GHCR images so existing image downloads are not broken. Those container images must be copied or rebuilt and published under the public store owner's GHCR namespace before their image URLs can be switched. The Knatum release workflow builds its own images. Do not change the Knots or Datum image references until the replacement images are publicly pullable.

## Knatum safety

The browser wallet accepts only a BIP84 account xpub and master fingerprint; it does not accept a mnemonic, passphrase, xprv or private key. Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Build and install status

The Knatum validation and multi-architecture web-image workflow is in [`.github/workflows/knatum-build.yml`](.github/workflows/knatum-build.yml). A passing CI build does not replace regtest transaction testing or live-node validation.

See [the current build status](knatum/BUILD-STATUS.md).
