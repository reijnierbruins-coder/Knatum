# Knatum integration — current verified repository state

Repository: reijnierbruins-coder/Knatum
Work branch: fix/knatum-existing-node-and-ui
Current base: main at 94be928703ddb653ed08914ae2b25b3de014f018

This branch addresses the first-install port collision, bundled-node defaults, dashboard navigation and native wallet-section navigation. It does not claim that a live Umbrel installation or a real-money wallet workflow has been tested.

## What this branch changes

- Detects an installed Knettermans BLAKE2b Knots app and reuses its node IP, RPC port, RPC cookie and data directory read-only.
- Reuses the matching Knettermans Datum app when installed; otherwise starts only the Datum service needed by Knatum.
- Detects and reuses the compatible PaulsCode BLAKE2b Knots/Datum pair.
- Uses Docker Compose profiles so Knatum does not start duplicate Knots, Datum, Tor or I2P services when existing services are reused.
- Keeps a self-contained bundled mode for a clean Umbrel installation.
- Seeds the bundled node with the known-good 5 GB prune defaults, disables block-filter indexes while pruning is active, repairs stale entrypoint-generated RPC configuration, and starts Tor/I2P before the bundled node.
- Adds a Back to Knatum link to proxied Knots and Datum HTML dashboards.
- Makes the wallet and signer-handoff section links native anchors, so they still navigate if the browser JavaScript bundle fails to load.
- Makes the signer panel explicitly describe the current scope: it is an Android offline-signing handoff guide, not an embedded browser signer.
- Updates the web image to 0.1.2 and expands CI validation for the profiles, hooks and navigation.

## Data safety

When an existing compatible node is detected, Knatum mounts its data directory read-only into the web service to read the RPC cookie. It does not stop, restart, copy, migrate, chown or delete that node's data.

When no compatible node is detected, Knatum uses its own app-data directory for the bundled node. The optional migration script remains copy-only and refuses to overwrite a non-empty destination. Do not run it for the normal existing-node reuse path.

## Validation

The branch's GitHub Actions run must pass:
1. Manifest and Compose validation, including manifest version 1.1 and the service profiles.
2. Shell syntax checks for the exports and lifecycle hooks.
3. Synthetic profile-selection tests for clean Umbrel, existing Knettermans services and the PaulsCode BLAKE2b pair.
4. Python security and dashboard-navigation tests.
5. Browser bundle build.
6. AMD64 and ARM64 image manifest checks.
7. Pull/run smoke test of the candidate web image and its health endpoint/assets.

A passing CI run does not replace testing on both target Umbrel machines. Still unverified until the user tests: live existing-node detection on the actual Umbrel host, live Knots RPC cookie access, node synchronization, Datum RPC connectivity, dashboard return navigation, Electrum scanning, Android PSBT round trip, regtest broadcast and production security review.

## Installation sequence

Review and merge this branch to main only after CI passes. The public repository can then be added in Umbrel under Community App Stores using:

https://github.com/reijnierbruins-coder/Knatum

The GHCR images must be publicly readable by the Umbrel host. Do not remove the old apps or their data as part of this test.
