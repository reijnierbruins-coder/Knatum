#!/usr/bin/env python3
"""Validate the development Store layout and owner-specific image references."""
from pathlib import Path
import json
import os
import yaml

root = Path(__file__).resolve().parents[1]
repository = os.environ.get("GITHUB_REPOSITORY", "reijnierbruins-coder/Knatum").strip("/")
owner, repo_name = repository.split("/", 1)
owner = owner.lower()
raw = f"https://raw.githubusercontent.com/{owner}/{repo_name}/main/"
store = yaml.safe_load((root / "umbrel-app-store.yml").read_text())
assert store["id"] == "knettermans"

app_ids = ("knettermans-knots", "knettermans-datum", "knettermans-knatum")
manifests = {}
composes = {}
for app_id in app_ids:
    folder = root / app_id
    manifest = yaml.safe_load((folder / "umbrel-app.yml").read_text())
    compose = yaml.safe_load((folder / "docker-compose.yml").read_text())
    assert manifest["id"] == app_id, (app_id, manifest.get("id"))
    assert manifest["id"].startswith(store["id"] + "-")
    assert compose.get("services")
    assert folder.parent == root
    manifests[app_id] = manifest
    composes[app_id] = compose

knots = manifests["knettermans-knots"]
datum = manifests["knettermans-datum"]
knatum = manifests["knettermans-knatum"]
assert knots["version"] == "29.5.1.1" and knots["port"] == 7154
assert datum["version"] == "1.1.3.1" and datum["port"] == 7159
assert knatum["version"] == "0.1.38" and knatum["port"] == 8080
assert "knettermans-knots" in datum["dependencies"]
assert knots["icon"] == raw + "Knots%20Pictogram%20.jpg"
assert datum["icon"] == raw + "Datum%20Pictogram.jpg"
assert knatum["icon"] == knots["icon"]
assert knatum["gallery"][0] == knots["icon"]
assert knatum["gallery"][1] == datum["icon"]
for manifest in manifests.values():
    for field in ("website", "repo", "support", "submission"):
        value = manifest.get(field, "")
        if value:
            assert f"github.com/{owner}/{repo_name}" in value, (field, value)

kver = knots["version"]
dver = datum["version"]
nver = knatum["version"]
assert composes["knettermans-knots"]["services"]["app"]["image"] == "ghcr.io/" + owner + "/knettermans-knots:" + kver
assert composes["knettermans-datum"]["services"]["gateway"]["image"] == "ghcr.io/" + owner + "/knettermans-datum:" + dver
services = composes["knettermans-knatum"]["services"]
assert services["web"]["image"] == "ghcr.io/" + owner + "/knatum:" + nver
assert services["app"]["image"] == "ghcr.io/" + owner + "/knatum-knots:" + nver
assert services["datum"]["image"].startswith("ghcr.io/" + owner + "/knettermans-datum:")

kcompose = (root / "knettermans-knots/docker-compose.yml").read_text()
dcompose = (root / "knettermans-datum/docker-compose.yml").read_text()
kexports = (root / "knettermans-knots/exports.sh").read_text()
torrc = (root / "knettermans-knots/torrc.template").read_text()
assert "APP_KNETTERMANS_KNOTS_P2P_PORT" in torrc
assert "APP_KNETTERMANS_KNOTS_RPC_PORT" in torrc
assert "APP_KNOTS_BLAKE2B" not in torrc
assert 'APP_KNETTERMANS_KNOTS_P2P_PORT="18446"' in kexports
assert 'APP_KNETTERMANS_KNOTS_RPC_PORT="18447"' in kexports
assert 'APP_KNETTERMANS_KNOTS_P2P_WHITEBIND_PORT="18448"' in kexports
assert "23338:23338" in dcompose
assert "APP_KNETTERMANS_DATUM_GATEWAY_IP" in (root / "knettermans-datum/exports.sh").read_text()
cfg = json.loads((root / "knettermans-datum/data/settings/datum_gateway_config.json").read_text())
assert cfg["stratum"]["listen_port"] == 23338
assert "KNETTERMANS_MAX_HASHRATE_TH_SEC 100.0" in (root / "scripts/patch_datum_source.py").read_text()
for asset in ("Knots Pictogram .jpg", "Datum Pictogram.jpg"):
    assert (root / asset).is_file(), asset
print("Validated all three Store manifests, root layout, pictograms, dependencies, ports and owner-specific GHCR references.")
