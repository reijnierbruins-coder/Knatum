# Knatum integration build — verified state

This file records the state of the standalone Knatum integration branch. It is deliberately explicit about what is and is not complete.

## Verified inputs

- Existing Knettermans Knots Umbrel packaging is present under `umbrel-main (3)/umbrel-main/knettermans-knots`.
- Existing Knettermans Datum Umbrel packaging is present under `umbrel-main (3)/umbrel-main/knettermans-datum`.
- Knots packaging is pinned to `paulscode/umbrel-bitcoin-blake2b` commit `3c7603b06b921a7d9c3cae52c259a18d7ebd82e7`.
- Datum packaging is pinned to `paulscode/datum-blake2b-startos` commit `a72764d672ffc0d91e5e78b9555050f8b9beb7b8`. Its Dockerfile has a further DATUM Gateway source pin that must be recorded before claiming a complete source mirror.
- The supplied Watch-Only Beta 1 archive and Offline Signer Beta Licensing Complete archive are available in the working session. Their Python engines and bundled `embit` library were extracted for the browser-port prototype.
- The watch-only engine includes BIP84 derivation, PSBT inspection and construction, Electrum-related wallet scanning helpers, and the 75-address gap-limit logic.
- The signer engine includes BIP39 validation, transaction-policy checks, local signing and signature verification. Preserve the project's unified SIGHASH_ALL policy byte `0x21`.

## Prototype verification

- The wallet-engine unit tests passed: 2 passed.
- The FastAPI wallet-core archive endpoint was corrected to resolve the archive one directory above the static app package.
- The browser cryptography design runs the Python engines in Pyodide in the browser. The server must never receive a mnemonic, passphrase, xprv or signing key.
- The Knots RPC bridge is intended to read the node cookie through a read-only mount and expose only a narrow RPC allow-list plus an explicit raw-transaction broadcast action.

## Not complete — do not install as a replacement node

1. The Wallet Generator Android Studio project ZIP has not been supplied in this working session. The required 21-word BIP39 generator, optional passphrase, fingerprint, account xpub and first receive address must be integrated and tested.
2. The current browser prototype is not a complete port of the Watch-Only app. Wallet discovery/scanning, UTXO selection, transaction creation, Electrum networking and the full signed-PSBT round trip still need implementation and tests.
3. The current browser prototype is not a complete port of the Signer app. QR/UR transfer and all required transaction-review details need implementation and tests. The Android Signer must remain available as the air-gapped signing option.
4. Knots and Datum are not yet consolidated into the same Knatum Umbrel app. Existing separate app definitions are present, but a safe single-app compose stack, internal service wiring, persistent settings migration and tested rollback plan are still required.
5. The existing Knots chain directory is `/data` inside the current Knots container. Any migration must preserve that exact data and must not uninstall or overwrite the existing app before a tested backup/rollback path exists.
6. The existing app-store package pins are not the same as vendored source. A complete self-owned source mirror must include Knots, Datum packaging, the exact DATUM Gateway source revision, all build scripts, dependency licences and reproducible image builds.
7. No Knatum image has yet passed a GitHub Actions build in this branch, and no Umbrel installation or live-node PSBT/broadcast test has been completed.

## Required completion gates

- Source and licence audit for every vendored upstream project and transitive source.
- CI builds for each target architecture and validates app manifests, compose, source pins and image health checks.
- Browser-only wallet crypto tests plus end-to-end tests against a disposable regtest node.
- Signer/watch-only PSBT round trip that verifies the exact `0x21` policy and confirms recipient, change, amount and fee before broadcast.
- Datum Stratum and dashboard tests using the existing port/configuration plan; do not silently change the current 23338 Umbrel Stratum mapping.
- Migration test using a copy of the existing Knots data directory; prove the new app can open it without a resync before planning any live cutover.
- Explicit user-controlled cutover and rollback. Never remove the existing Knots or Datum apps automatically.

This is a build-state record, not a release claim.