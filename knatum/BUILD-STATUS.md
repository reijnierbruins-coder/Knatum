# Knatum — development build status

## Repository and Store

- Development Store: this repository.
- Future publication repository: `knettermangh/umbrel`.
- Store ID: `knettermans`.
- App folders: `knettermans-knots`, `knettermans-datum`, and `knettermans-knatum`, all at the repository root.

The app manifests use the current development image namespace. Store artwork and publication metadata are configured for the future publication repository; that destination must be populated before those assets can be served from it.

## Current app versions

- Knatum: `0.1.40`.
- Knettermans Knots: `29.5.1.1`.
- Knettermans Datum: `1.1.3.2`.

Knatum runs its own Knots, Datum, Tor and I2P services; it does not depend on separately installed Knettermans apps.

## Image publishing

The current standalone build workflow builds the Knatum web and bundled Knots images. The separate standalone Knots and Datum app images must also be published with tags matching their app manifests before those apps can be installed. Knatum's Datum service likewise requires its matching image. Changing a Compose reference does not create or publish an image.

## Validation and live testing

A passing GitHub Actions run validates only the repository checks, test suite and image builds actually included in the workflow. It does not prove that a live Umbrel host can install the Store, or that a live node syncs and mines correctly.

Still requires live verification on Umbrel:

- Install/update of each app from the development Store.
- Knatum startup recovery on an installation missing `tor-control.env`.
- Knots RPC connectivity and node synchronization.
- Datum status, configuration save/restart and miner connectivity.
- Watch-only wallet address discovery, balances and transaction history.
- Android offline signer PSBT round trip and regtest broadcast.

## Final publication

Only after development is accepted, transfer the ZIP contents to the root of `knettermangh/umbrel`, switch manifest/pictogram and image references to the destination owner, and publish all matching image tags there. Do not point the development Store at the destination repository during testing.
