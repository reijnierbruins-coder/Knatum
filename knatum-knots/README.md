# Knatum's pinned BLAKE2b Knots dashboard

This image is built from the BLAKE2b branch of
[paulscode/umbrel-bitcoin-blake2b](https://github.com/paulscode/umbrel-bitcoin-blake2b),
pinned to the immutable commit in [UPSTREAM.lock](UPSTREAM.lock).

Only the upstream React dock component is overridden. The build retains the
upstream BLAKE2b backend, node binary base image, data-directory layout,
runtime entrypoint, and application configuration. Do not substitute the
similarly named SHA256 dashboard repository: it follows a different chain.

The override is kept in
`overrides/apps/ui/src/components/Layout/Dock.tsx`. It adds ordinary
same-origin links for Datum, Wallet, and Signer beside the three original
Radix tabs. Those links deliberately use full-page anchors because the
Knatum gateway owns `/datum/` and `/wallet`; they must not be handled by the
Knots React Router wildcard route.

The image workflow checks both the pinned Git commit and the original Dock.tsx
blob before applying the override, builds linux/amd64 and linux/arm64 images,
then tests the built dashboard through the actual Knatum web proxy with a
headless browser.

The custom image tag follows the Knatum app version. Its internal Bitcoin
Knots binary remains the upstream BLAKE2b 29.5.1.0 build.
