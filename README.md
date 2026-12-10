# Knettermans Umbrel App Store

This repository is the source for the complete Knettermans community app store. Its intended public Umbrel Store URL is **https://github.com/knettermangh/umbrel**.

## Apps

All three apps are installed separately from the same store:

- **Knettermans Knots** (`knettermans-knots`) — standalone BLAKE2b Knots node.
- **Knettermans Datum** (`knettermans-datum`) — DATUM Gateway for Sia-style ASIC miners; depends on Knettermans Knots.
- **Knatum** (`knettermans-knatum`) — integrated Knots, Datum, watch-only wallet and signer handoff workspace.

Each app directory is at the repository root beside `umbrel-app-store.yml`, as required by Umbrel community stores.

## Important image publishing note

All app Compose files now point to the canonical `ghcr.io/knettermangh` namespace. Before the store is installable from the new repository, the standalone Knots and Datum images must be rebuilt or republished under that namespace. The Knatum workflow builds the Knatum web and Knatum Knots images under the owner of whichever repository hosts this workflow; after it is uploaded to `knettermangh/umbrel`, those builds publish under `ghcr.io/knettermangh`. The standalone Knots and Datum images still need their own publishing step.

## Knatum safety

The browser wallet accepts only a BIP84 account xpub and master fingerprint; it does not accept a mnemonic, passphrase, xprv or private key. Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Build and install status

The Knatum validation and multi-architecture web-image workflow is in [`.github/workflows/knatum-build.yml`](.github/workflows/knatum-build.yml). A passing CI build does not replace regtest transaction testing or live-node validation.

See [the current build status](knatum/BUILD-STATUS.md).
