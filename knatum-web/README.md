# Knatum web workspace

The Knatum workspace combines an online Wallet Generator, a Knots-RPC-only watch-only wallet, and an offline-signing handoff.

## Wallet Generator

- Generates a 21-word English BIP39 recovery phrase from 224 bits of browser-generated cryptographic entropy.
- Validates entered phrases and their checksum; supports an optional BIP39 passphrase and prefix-based English word suggestions.
- Derives the master fingerprint, BIP84 account xpub at `m/84'/0'/0'`, and native SegWit receive addresses at `m/84'/0'/0'/0/index`.
- Provides copy actions and QR codes for the first/current receive address, account xpub, master fingerprint, and the combined `knettermans-watch-only` public-wallet import format.
- Recovery phrases and passphrases remain in browser memory and are never sent to the Knatum server or included in QR codes.

**Security warning:** This generator runs in an online browser. Generating wallets offline on an air-gapped device is strongly advised. A compromised computer, browser, extension or website could expose recovery material. Use at your own risk; this software has not been independently audited.

## Watch-only wallet and QR transport

- BIP84 account xpub only; no mnemonic, passphrase or private key is accepted by the watch-only wallet.
- Receive/change address derivation and Knots RPC descriptor scanning for the current UTXO set.
- Knatum connects automatically to its own Knots RPC using the configured internal URL and node cookie. No Electrum service or manual RPC QR setup is required.
- Static address and public-wallet QR codes, recipient/xpub/fingerprint QR scanning, and camera/image QR import.
- PSBT QR exchange uses the Android apps' `ur:crypto-psbt` registry format: one static QR for PSBTs up to 450 bytes and animated fountain fragments with 100-byte fragment length for larger PSBTs. This matches the Knettermans Android Watch-only Wallet and Signer transport.
- The Android Knettermans XBT Signer signs the exported PSBT offline. Imported signatures are checked before Knots finalizes the PSBT and runs `testmempoolaccept`; broadcast remains an explicit user action.
- Webcam scanning requires a secure browser context (HTTPS) and camera permission. Image-file QR scanning remains available as a fallback.

## Build locally

```bash
npm install
npm run build
python -m pip install -r requirements.txt
uvicorn main:app --app-dir app --host 127.0.0.1 --port 8080
```

The container build downloads no browser runtime from a CDN. JavaScript dependencies are bundled at image build time.

The Knots and DATUM dashboards' same-origin WebSocket connections are bridged to their respective internal services by the Knatum web proxy.
