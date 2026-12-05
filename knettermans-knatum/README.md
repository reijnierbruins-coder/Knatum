# Knatum — integrated Knettermans Umbrel workspace

Knatum provides one Umbrel entry point for the BLAKE2b Knots node, DATUM Gateway and browser watch-only wallet. It detects compatible BLAKE2b node/gateway apps already installed on the Umbrel and reuses them instead of starting duplicate services. If no compatible node is found, it starts its own Knots, Tor, I2P and Datum services.

The Wallet Generator is intentionally deferred. The web wallet is watch-only. Signing remains on the separate Android Knettermans Offline Signer; the signer panel in Knatum is a handoff guide, not an embedded browser signer.

## Node and gateway selection

At app startup, `exports.sh` selects one of these modes:

| Detected app-data directories | Knatum behavior |
|---|---|
| `knettermans-knots` | Reuses the existing Knettermans node and its RPC cookie. Starts only Knatum's Datum service unless `knettermans-datum` is also installed. |
| `knettermans-knots` and `knettermans-datum` | Reuses both existing Knettermans services. Knatum starts only its web workspace. |
| `paulscode-knots-blake2b` and `paulscode-datum-blake2b` | Reuses the existing PaulsCode BLAKE2b node and gateway. Knatum starts only its web workspace. |
| No compatible BLAKE2b node | Starts the bundled Knatum Knots, Tor, I2P and Datum services. |

When reusing an existing node, the node data directory is mounted into the Knatum web container read-only so it can read the RPC cookie. Knatum does not stop, restart, copy, migrate, chown or delete that node's data. The existing app remains responsible for running and synchronizing the node.

If an existing node is installed but stopped, start it from Umbrel. Knatum will not launch a second node to replace it.

The mode is selected from the installed app-data directory IDs. If you have renamed or manually moved an app-data directory, the automatic detection will not match it.

## Wallet workflow

- Import a BIP84 account xpub and its master fingerprint. Private keys and recovery phrases are never requested by the web app.
- Connect to a private LAN or Tailscale Electrum server (Fulcrum/Frigate-compatible Electrum protocol).
- Scan receive and change branches with the 75-address gap limit.
- Review addresses, transaction IDs and UTXOs; coinbase outputs use the existing maturity thresholds (6,480 confirmations before height 979920 and 25,920 from height 979920).
- Create a BIP84 PSBT with per-input unified SIGHASH_ALL (0x21), compact witness UTXOs and BIP32 derivation metadata.
- Save the unsigned PSBT and sign it on the Android Offline Signer. Import the signed PSBT back into Knatum.
- The browser checks the wallet fingerprint, BIP84 derivation paths and 0x21 signature markers. Knots then finalizes and checks the transaction against the mempool. Broadcasting requires a separate explicit confirmation.

The browser wallet deliberately does not request seed material. The Android app remains the air-gapped signer. The signer handoff panel does not launch or perform signing inside the browser. A browser page cannot protect secrets from a compromised Umbrel host.

## Integrated services and ports

When Knatum runs its own services:

| Service | Host port | Container port |
|---|---:|---:|
| Knatum web workspace | Umbrel app proxy | 8080 |
| Knots dashboard | via Knatum app proxy at `/knots/` | 3000 |
| Datum dashboard | via Knatum app proxy at `/datum/` | 7152 |
| Knots P2P | 18446 | 18446 |
| Knots RPC | 18447 | 18447 |
| Knots whitebind | internal only | 18448 |
| Datum Stratum | 23338 | 23338 |

When existing Knettermans services are reused, their existing ports remain unchanged (Knots P2P/RPC 18446/18447; Datum Stratum 23338). When the PaulsCode BLAKE2b pair is reused, its existing ports remain unchanged (Knots P2P/RPC 18444/18443; Datum Stratum 23336).

The Knots and Datum dashboards are reverse-proxied through Knatum. A **Back to Knatum** link is added to their HTML dashboards. Knots RPC is not published by Knatum; in external mode, the original node app continues to own its RPC port and data.

## Bundled-node defaults

A fresh bundled installation starts with a 5 GB prune target and block-filter indexes disabled, matching the known-good Knettermans Knots defaults for a pruned node. If a migrated settings file enables block-filter indexes while pruning is active, the pre-start hook disables those incompatible indexes. The hook also preserves and moves aside an old entrypoint-generated bitcoin.conf that can cause duplicate RPC bind failures, repairs ownership of node configuration files, and starts Tor/I2P before Knots so the first node start receives its hidden-service configuration. Existing chain data is not deleted.

Tor control credentials are generated locally by the app's pre-install hook before Docker Compose pulls images. The generated secret is stored in the app-data directory with restrictive permissions; Tor receives only the derived `HashedControlPassword`.

## Images

Knots and Datum use Knettermans-owned GHCR images. The web image is built from `knatum-web/` and published by `.github/workflows/knatum-build.yml`. Tor and i2pd are pinned infrastructure images.

## Deliberate data migration

Automatic reuse is preferred when the existing compatible node app is installed. Do not run the migration script for that case.

The optional `scripts/migrate-knots-data.sh` is only for a deliberate move to Knatum's own bundled node data directory. It requires the source Knots and Datum apps to be stopped, refuses a non-empty destination, copies rather than moves, and never deletes the source. Back up the node first and verify the copied chain before removing any old app.

## Release caution

This is an integrated development release, not a security-audited production wallet. Test the PSBT round trip against a disposable/regtest node before real funds. The existing Android offline signer should remain the trusted signing device.
