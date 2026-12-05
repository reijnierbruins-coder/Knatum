# Knatum integration — current verified repository state

Repository: `reijnierbruins-coder/Knatum`
Development branch for Umbrel store readiness: `fix/umbrel-store-readiness`

This PR prepares the existing integration for Umbrel community-store discovery and adds a corrected CI path. It does not claim that a live Umbrel installation or a real-money wallet workflow has been tested.

## What this change addresses

- Places the app definition at repository root in `knettermans-knatum/`, beside `umbrel-app-store.yml`, as required by the community app-store layout.
- Updates CI, documentation and validation paths to match the root-level app directory.
- Runs the multi-architecture image build and container smoke test for same-repository pull requests, rather than only on pushes to the default branch.
- Makes the Docker architecture checks tolerate variable whitespace in Buildx output.
- Generates a random Tor control password locally on the Umbrel host, stores it in the app-data directory with mode 600, and derives the Tor `HashedControlPassword` at startup. No fixed password or fixed hash is stored in the repository.

## Existing implementation

The app combines Knettermans Bitcoin Knots, Knettermans Datum Gateway, Tor, i2pd, the Knatum browser watch-only wallet and an offline-signing handoff to the Android Knettermans Offline Signer. The Wallet Generator remains intentionally excluded.

The browser wallet uses a BIP84 account xpub and fingerprint, a private Electrum connection, a 75-address gap limit, UTXO review, PSBT construction and offline signing handoff. It does not request seed phrases or private keys.

## Data safety

The app uses its own app-data directory. The migration script is copy-only and refuses to overwrite a non-empty destination. This PR does not install Knatum, stop existing services, copy chain data, or alter the user's live Knots/Datum data. Keep the old app-data directories and a backup until a separate migration rehearsal has been completed.

## Validation still required

The new GitHub Actions run must pass all of the following:
1. Manifest and Compose validation with the root-level app path.
2. Python security tests.
3. Browser bundle build.
4. AMD64 and ARM64 image manifest checks.
5. Pull and run the published candidate image.
6. HTTP health endpoint, dashboard HTML and bundled JavaScript smoke checks.

Even if CI passes, the following remain unverified: adding the store to the live Umbrel host, Knots/Datum service startup against a copied pruned chain, live Electrum scanning, Android PSBT round trip, regtest broadcast, and production security review.

## Installation sequence

After the PR is reviewed and merged to `main`, the public repository can be added in Umbrel under Community App Stores using:

`https://github.com/reijnierbruins-coder/Knatum`

The GHCR images must be publicly readable by the Umbrel host. Do not remove the old apps or their data until the migration has been tested and the new stack is verified.
