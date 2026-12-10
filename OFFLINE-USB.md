# Store ZIP transfer

The GitHub **Download ZIP** archive contains Store source files only. It does not contain Docker images and is not an offline installer.

Add the development Store to Umbrel:

```
https://github.com/reijnierbruins-coder/Knatum
```

To transfer the finished Store to the publication repository:

1. Download the ZIP from this development repository and extract it.
2. Upload the contents inside the extracted folder—not the wrapper folder—to the root of `knettermangh/umbrel`.
3. Update repository, pictogram and image references, and publish all matching image tags under `ghcr.io/knettermangh` before adding the destination Store to Umbrel.

The optional `install-offline.sh` script only stages the three app directories, Store metadata and pictograms in a local Umbrel app-store directory. It does not load or build images. Knots still synchronizes its configured pruned chain on first start.
