# Knatum web workspace

The web container is a watch-only wallet and an offline-signing handoff, not a browser seed wallet.

## Wallet behavior

- BIP84 account xpub only; no mnemonic, passphrase or private key is accepted.
- Receive and change address derivation through BIP32.
- Knots RPC descriptor scanningN-RPC scan for history and UTXOs, using the existing 75-address gap limit.
- Knots RPC descriptor scanningnations are restricted to private/LAN and Tailscale address ranges; TLS is certificate-verified.
- PSBT construction validates each previous transaction/output, excludes immature coinbase outputs, sets RBF sequence, adds BIP32 derivation metadata and sets SIGHASH 0x21 on each input.
- The Android Knettermans Offline Signer signs the exported PSBT offline.
- Imported signatures are checked for the wallet fingerprint, BIP84 path, derived public key, spent script and SIGHASH 0x21. Knots then finalizes the PSBT and runs testmempoolaccept before the explicit broadcast action.

## Build locally

```bash
npm install
npm run build
python -m pip install -r requirements.txt
uvicorn main:app --app-dir app --host 127.0.0.1 --port 8080
```

The container build downloads no browser runtime from a CDN. JavaScript dependencies are bundled at image build time.


## Watch-only wallet data source

The watch-only wallet derives BIP84 receive/change addresses in the browser and asks the installed Knettermans Knots RPC to scan the current UTXO set with ranged descriptors. It uses the node's RPC cookie when available and falls back to the existing app's saved RPC username/password. No Electrum service is required. Because the standard UTXO scan does not enumerate spent-address history, complete historical transaction lists are not shown; current unspent outputs, confirmations and coinbase maturity are available for PSBT construction.
