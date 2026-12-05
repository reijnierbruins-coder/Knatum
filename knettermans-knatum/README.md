# Knatum — integrated Knettermans Umbrel workspace

Knatum provides one Umbrel entry point for its own isolated BLAKE2b Knots node, DATUM Gateway and browser watch-only wallet. It always runs its own Knots, Tor, I2P and Datum services; separately installed Knettermans apps are left untouched.

The Wallet Generator is intentionally deferred. The web wallet is watch-only. Signing remains on the separate Android Knettermans Offline Signer; the signer panel in Knatum is a handoff guide, not an embedded browser signer.

## Node and gateway selection

Knatum always uses its own app-data directories and bundled services:

| Service | Knatum behavior |
|---|---|
| Knots and Datum | Always run in Knatum-owned containers with Knatum-owned data directories. |
| Existing standalone apps | Remain installed and are not mounted, stopped, changed or reused. |

Knatum does not mount, stop, restart, copy, migrate, chown or delete the data belonging to the separately installed apps.

## Wallet workflow

- Import a BIP84 account xpub and its master fingerprint. Private keys and recovery phrases are never requested by the web app.
- Scan the receive and change branches through Knatum's own authenticated Knots RPC UTXO scan.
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
| Datum dashboard/API | via Knatum app proxy at `/datum/` | 7153 |
| Knots P2P | 19446 | 18446 |
| Knots RPC | 19447 | 18447 |
| Knots whitebind | internal only | 18448 |
| Datum Stratum | 24338 | 23338 |

When existing Knettermans services are reused, their existing ports remain unchanged (Knots P2P/RPC 18446/18447; Datum Stratum 23338). When the PaulsCode BLAKE2b pair is reused, its existing ports remain unchanged (Knots P2P/RPC 18444/18443; Datum Stratum 23336).

The Knots and Datum dashboards are reverse-proxied through Knatum. A **Back to Knatum** link is added to their HTML dashboards. Knatum publishes its RPC endpoint on host port 19447 while the node listens internally on 18447. The existing standalone apps retain their own ports and data.

## Bundled-node defaults

A fresh bundled installation starts with a 5 GB prune target and block-filter indexes disabled, matching the known-good Knettermans Knots defaults for a pruned node. If a migrated settings file enables block-filter indexes while pruning is active, the pre-start hook disables those incompatible indexes. The hook also preserves and moves aside an old entrypoint-generated bitcoin.conf that can cause duplicate RPC bind failures, repairs ownership of node configuration files, and starts Tor/I2P before Knots so the first node start receives its hidden-service configuration. Existing chain data is not deleted.

Tor control credentials are generated locally by the app's pre-install hook before Docker Compose pulls images. The generated secret is stored in the app-data directory with restrictive permissions; Tor receives only the derived `HashedControlPassword`.

## Images

Knots and Datum use Knettermans-owned GHCR images. The web image is built from `knatum-web/` and published by `.github/workflows/knatum-build.yml`. Tor and i2pd are pinned infrastructure images.

## Deliberate data migration

The optional `scripts/migrate-knots-data.sh` is only for a deliberate move to Knatum's own bundled node data directory. It requires the source Knots and Datum apps to be stopped, refuses a non-empty destination, copies rather than moves, and never deletes the source. Back up the node first and verify the copied chain before removing any old app.

## Release caution

This is an integrated development release, not a security-audited production wallet. Test the PSBT round trip against a disposable/regtest node before real funds. The existing Android offline signer should remain the trusted signing device.
