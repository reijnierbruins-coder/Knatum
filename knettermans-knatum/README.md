# Knatum — integrated Knettermans Umbrel app

Knatum is one Umbrel installation containing the Knettermans BLAKE2b Knots node, Knettermans Datum Gateway, a browser watch-only wallet and an offline-signing handoff to the Android Knettermans Offline Signer. The Wallet Generator is intentionally deferred.

## Wallet workflow

- Import a BIP84 account xpub and its master fingerprint. Private keys and recovery phrases are never requested by the web app.
- Connect to a private LAN or Tailscale Electrum server (Fulcrum/Frigate-compatible Electrum protocol).
- Scan receive and change branches with the 75-address gap limit.
- Review addresses, transaction IDs and UTXOs; coinbase outputs use the existing maturity thresholds (6,480 confirmations before height 979920 and 25,920 from height 979920).
- Create a BIP84 PSBT with per-input unified SIGHASH_ALL (0x21), compact witness UTXOs and BIP32 derivation metadata.
- Save the unsigned PSBT and sign it on the Android Offline Signer. Import the signed PSBT back into Knatum.
- The browser checks the wallet fingerprint, BIP84 derivation paths and 0x21 signature markers. Knots then finalizes and checks the transaction against the mempool. Broadcasting requires a separate explicit confirmation.

The browser wallet deliberately does not request seed material. The Android app remains the air-gapped signer. A browser page cannot protect secrets from a compromised Umbrel host.

## Integrated services and ports

| Service | Host port | Container port |
|---|---:|---:|
| Knatum web workspace | Umbrel app proxy | 8080 |
| Knots dashboard | via Knatum app proxy at `/knots/` | 3000 |
| Datum dashboard | via Knatum app proxy at `/datum/` | 7152 |
| Knots P2P | 18446 | 18446 |
| Knots RPC | 18447 | 18447 |
| Knots whitebind | internal only | 18448 |
| Datum Stratum | 23338 | 23338 |

The Knots and Datum dashboards are reverse-proxied through the Umbrel app proxy. Knots RPC remains published on the established LAN port 18447 for the existing Android watch-only wallet and other local clients; protect it with the existing RPC credentials and firewall. The web container reads the node cookie through a read-only mount. Electrum destinations are restricted to private/LAN or Tailscale IP ranges.

## Tor control authentication

The Tor control password is generated locally by the app's `pre-install` hook on the Umbrel host and stored in the app-data directory with restrictive permissions. This happens before Docker Compose pulls images because Compose validates the Knots service's `env_file` during the pull step. The `pre-start` hook validates the same file and derives Tor's `HashedControlPassword`. No fixed control password or fixed password hash is shipped in the repository. Keep the app-data directory private and backed up.

## Images

Knots and Datum use Knettermans-owned GHCR images. The web image is built from `knatum-web/` and published by `.github/workflows/knatum-build.yml`. Tor and i2pd are pinned infrastructure images.

## Existing node migration

Knatum uses its own app-data directory. It does not automatically attach to the old app's live chain data.

1. Back up the existing node data.
2. Stop the old Knettermans Knots and Datum apps. Keep them installed so their RPC credentials and original data remain available.
3. Before installing Knatum, run the migration script on the Umbrel host with `STOPPED=YES`, setting `SOURCE` and `DEST` if paths differ:
   ```bash
   STOPPED=YES ./scripts/migrate-knots-data.sh
   ```
4. Add the Knatum store and install the app. It will use the copied chain data; confirm the existing chain height, node health, Datum dashboard and Stratum service.
5. Keep the old app-data directories and backup until the new stack is proven stable.

The script copies data and settings only. It never deletes or edits the source. Never run two Knots processes against the same data directory.

## Community App Store

Umbrel reads app definitions from the repository root. The `knettermans-knatum/` directory is therefore a sibling of `umbrel-app-store.yml`. Once this branch is merged to `main`, add `https://github.com/reijnierbruins-coder/Knatum` as a community store in Umbrel. The repository and GHCR packages must be readable by the Umbrel host.

## Release caution

This is an integrated development release, not a security-audited production wallet. Test the PSBT round trip against a disposable/regtest node before real funds. The existing Android offline signer should remain the trusted signing device.
