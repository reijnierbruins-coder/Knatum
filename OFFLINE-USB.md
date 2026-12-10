# USB bundle

The GitHub Actions build creates `knettermans-umbrel-offline.zip` containing both Umbrel app folders and a Docker image archive for the matching GHCR image tags.

On the Umbrel host, extract the ZIP and run:

```bash
./install-offline.sh
```

The script loads the prebuilt images and stages the community-store files under `~/umbrel/app-stores/knettermans`. If your umbrelOS release does not automatically discover a locally staged store, add the GitHub store URL in App Store → ⋯ → Community App Stores when network access is available.

The USB bundle avoids downloading the Docker images during installation. It does not contain a copy of the Bitcoin blockchain; Knots still synchronizes its configured pruned chain on first start.
