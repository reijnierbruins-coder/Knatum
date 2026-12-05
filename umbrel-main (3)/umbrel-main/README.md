# Knettermans Umbrel App Store

Community app store with two separately installable BLAKE2b-chain apps.

- **Knettermans Knots** — Bitcoin Knots BLAKE2b node, based on Paul Lamb's companion code (upstream 29.5.1.0; Knettermans image 29.5.1.1).
- **Knettermans Datum** — DATUM Gateway for BLAKE2b miners, based on Paul Lamb's 1.1.3.0 companion code (Knettermans image 1.1.3.1).

## Add this store

In umbrelOS: App Store → ⋯ → Community App Stores → Add.

Store URL: https://github.com/reijnierbruins-coder/umbrel

## Port separation

| Service | Port |
|---|---:|
| Knettermans Knots dashboard | 7154 |
| Knettermans Datum dashboard | 7159 |
| Knots P2P | 18446 |
| Knots RPC | 18447 |
| Knots whitebind (container-only) | 18448 |
| Datum Stratum | 23338 |

The node and gateway use separate container addresses (10.21.21.64 and 10.21.21.65). The Knots Tor and I2P services also have separate addresses. These allocations were selected to avoid the original Bitcoin Knots and Datum apps; verify availability on the target Umbrel before deployment.

## Datum admission cap

The custom Datum image enforces a 100 TH/s aggregate estimated-hashrate admission cap. New miners are refused when the measured fleet is already at the cap; a newly connected miner that pushes the rolling accepted-share estimate above 100 TH/s is disconnected. The first estimate needs a completed share-statistics window, so a new connection can briefly appear before that estimate is available.

## Reproducible source pins

- Knots UI/backend: `paulscode/umbrel-bitcoin-blake2b` commit `3c7603b06b921a7d9c3cae52c259a18d7ebd82e7`.
- Datum packaging/source pin: `paulscode/datum-blake2b-startos` commit `a72764d672ffc0d91e5e78b9555050f8b9beb7b8`; its Dockerfile pins the DATUM gateway source commit.
- App definitions originate from `paulscode/umbrel-store`.

The build workflow replaces upstream dashboard logos and favicons with the two pictograms in this repository, then builds and publishes the custom images to GHCR. It also attempts to make both GHCR packages public so Umbrel can pull them. See `OFFLINE-USB.md` for the USB bundle.

## Attribution

The BLAKE2b node and DATUM gateway implementations are derived from Paul Lamb's public code. Knettermans app packaging, branding, port separation, and the admission-cap patch are maintained here.
