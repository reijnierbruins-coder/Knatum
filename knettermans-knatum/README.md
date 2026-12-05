# Knatum — integrated Knettermans Umbrel app

Knatum is packaged as one Umbrel app with four integrated components:

1. **Knettermans Knots** — BLAKE2b Bitcoin node and its full node dashboard.
2. **Knettermans Datum** — BLAKE2b DATUM Gateway and miner dashboard.
3. **Watch-only wallet workspace** — xpub/fingerprint-based wallet operations.
4. **Offline signing workspace** — local signing workflow; keep the Android Signer as the air-gapped option.

The Wallet Generator is intentionally not part of this release.

## Images and runtime independence

The Knots and Datum containers use Knettermans-owned GHCR images:

- `ghcr.io/reijnierbruins-coder/knettermans-knots:29.5.1.1`
- `ghcr.io/reijnierbruins-coder/knettermans-datum:1.1.3.1`

They are not runtime dependencies on Paul's Umbrel apps or app store. The web workspace is published as `ghcr.io/reijnierbruins-coder/knatum:0.1.0`. Tor and i2pd are pinned third-party infrastructure images.

The current source pins for the custom node and gateway images are documented in the repository's existing app-store README. A fully self-contained source mirror still requires the exact upstream source trees and all their licence files to be vendored; image ownership and runtime independence do not by themselves mean every upstream source file is mirrored here.

## Ports

| Service | Host port | Container port |
|---|---:|---:|
| Knatum web workspace | Umbrel app proxy | 8080 |
| Knots dashboard | 7156 | 3000 |
| Datum dashboard | 7157 | 7152 |
| Knots P2P | 18456 | 18456 |
| Knots RPC | not published | 18457 |
| Knots whitebind | internal only | 18458 |
| Datum Stratum | 23339 | 23338 |

The alternate host ports allow Knatum to be installed beside the old separate Knettermans apps during preparation. Once the old apps are stopped and the migration is verified, ports can be switched to the previous public values (7154, 7159, 18446 and 23338) in a later controlled release.

## Install from this repository

The Umbrel community app store reads the repository's default branch. The integration branch is `knatum/standalone-build`; it must be merged to `main` (or selected as the store's configured branch, if supported by your umbrelOS version) before adding the store URL:

`https://github.com/reijnierbruins-coder/Knatum`

In Umbrel: App Store → ⋯ → Community App Stores → Add.

## Existing node migration — do not skip

Knatum creates its own data directory. It does **not** automatically attach to or overwrite the old Knettermans Knots data.

1. Back up the existing node data.
2. Stop the old Knettermans Knots and Datum apps. Do not uninstall them.
3. Run `scripts/migrate-knots-data.sh` on the Umbrel host, setting `SOURCE` and `DEST` if your paths differ.
4. Start Knatum and verify the existing chain opens and the expected height is shown.
5. Check the Knots dashboard, RPC, Datum dashboard and Stratum connection.
6. Keep the old app data until the new stack has been stable and independently backed up.

The migration script copies data only. It refuses to overwrite a non-empty destination and does not delete the source. Never run two Knots processes against the same data directory.

## Credentials and wallet safety

Knots RPC credentials are persisted in Knatum's private app data and are not published to the browser. The web bridge mounts the node data directory read-only to read the cookie. RPC is not published to the host. Wallet seeds and passphrases must never be sent to the server or logged. A browser signer cannot provide the same assurance as a genuinely offline device: a compromised Umbrel host could serve altered JavaScript. Keep the Android Offline Signer for air-gapped signing.

## Status

This package combines the existing node and gateway images into one Umbrel installation. The browser wallet port and its end-to-end PSBT workflow still require full integration and verification before this can be described as a production-ready wallet release. Do not use the browser signer with real funds until those tests and an independent security review are complete.
