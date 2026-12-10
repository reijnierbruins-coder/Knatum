# Knettermans Umbrel App Store

This repository is the **development Umbrel Store** for Knettermans apps.

- **Development Store (use this during testing):** https://github.com/reijnierbruins-coder/Knatum
- **Final publication Store (use only when development is complete):** https://github.com/knettermangh/umbrel

## Apps

- **Knettermans Knots** (`knettermans-knots`) — standalone BLAKE2b Knots node.
- **Knettermans Datum** (`knettermans-datum`) — DATUM Gateway for Sia-style ASIC miners; depends on Knettermans Knots.
- **Knatum** (`knettermans-knatum`) — integrated Knots, Datum, watch-only wallet and signer-handoff workspace.

All three app directories and both pictogram assets are at the repository root beside `umbrel-app-store.yml`. Knatum and Knettermans Knots share the Knots pictogram; Datum uses its own.

## Development image publishing

Compose files use `ghcr.io/reijnierbruins-coder` during development. The Knatum workflow builds the Knatum web and bundled Knots images under the owner of the repository running the workflow.

The separate standalone Knots and Datum images are **not built by the current Knatum workflow**. Their matching tags must already be published and publicly pullable under `ghcr.io/reijnierbruins-coder` before installing those apps. Knatum also uses the Datum image, so that image must be available for a complete Knatum installation. Changing a Compose reference does not create or publish an image.

## Moving to the final Store

After development and testing are complete:

1. Download the ZIP from this repository and extract it.
2. Upload the **contents** of the extracted folder—not the wrapper folder—to the root of `knettermangh/umbrel`.
3. Change manifest, pictogram and standalone image references from this development repository/namespace to `knettermangh/umbrel` and `ghcr.io/knettermangh`.
4. Run the destination repository's build/publish workflow so the Knatum images are published under the destination owner. Publish the standalone Knots and Datum images there too.
5. Add the destination Store to Umbrel only after all referenced image tags are available.

Keep the development Store pointed at this repository while development continues.

## Knatum safety

The browser wallet accepts only a BIP84 account xpub and master fingerprint; it does not accept a mnemonic, passphrase, xprv or private key. Keep the Android signer air-gapped for real funds. The web workspace has not undergone an independent security audit.

## Validation

The Knatum validation and multi-architecture web-image workflow is in [`.github/workflows/knatum-build.yml`](.github/workflows/knatum-build.yml). A passing CI build does not replace regtest transaction testing or live-node validation. See [the current build status](knatum/BUILD-STATUS.md).
