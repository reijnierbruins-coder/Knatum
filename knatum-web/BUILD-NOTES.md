# Browser build notes

The browser wallet intentionally uses `@bitcoin-js/tiny-secp256k1-asmjs` rather than the WebAssembly build of `tiny-secp256k1`. This avoids a runtime WASM asset loader in the static Umbrel app and keeps the secp256k1 implementation entirely in the browser bundle.

The browser bundle also includes the `events` and `stream-browserify` shims required by the bitcoinjs dependency graph. These are browser compatibility shims; they do not enable Node APIs on the server.

The browser wallet is watch-only. Mnemonics, passphrases and private keys are never sent to the Knatum web service.

The watch-only wallet uses Knots Core RPC descriptor scanning (`getdescriptorinfo` / `scantxoutset`) rather than an Electrum server. This returns current UTXOs, not complete spent-address history.
