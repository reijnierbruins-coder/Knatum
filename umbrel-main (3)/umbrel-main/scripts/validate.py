#!/usr/bin/env python3
from pathlib import Path
import json, re, yaml

root=Path(__file__).resolve().parents[1]
store=yaml.safe_load((root/"umbrel-app-store.yml").read_text())
assert store["id"]=="knettermans"
for app_id in ("knettermans-knots","knettermans-datum"):
    folder=root/app_id
    manifest=yaml.safe_load((folder/"umbrel-app.yml").read_text())
    compose=yaml.safe_load((folder/"docker-compose.yml").read_text())
    assert manifest["id"]==app_id, (app_id,manifest.get("id"))
    assert manifest["id"].startswith(store["id"]+"-")
    assert compose.get("services")
knots=yaml.safe_load((root/"knettermans-knots/umbrel-app.yml").read_text())
datum=yaml.safe_load((root/"knettermans-datum/umbrel-app.yml").read_text())
assert knots["version"]=="29.5.1.1" and knots["port"]==7154
assert datum["version"]=="1.1.3.1" and datum["port"]==7159
assert "knettermans-knots" in datum["dependencies"]
kcompose=(root/"knettermans-knots/docker-compose.yml").read_text()
dcompose=(root/"knettermans-datum/docker-compose.yml").read_text()
kexports=(root/"knettermans-knots/exports.sh").read_text()
torrc=(root/"knettermans-knots/torrc.template").read_text()
assert "APP_KNETTERMANS_KNOTS_P2P_PORT" in torrc
assert "APP_KNETTERMANS_KNOTS_RPC_PORT" in torrc
assert "APP_KNOTS_BLAKE2B" not in torrc
assert 'APP_KNETTERMANS_KNOTS_P2P_PORT="18446"' in kexports
assert 'APP_KNETTERMANS_KNOTS_RPC_PORT="18447"' in kexports
assert 'APP_KNETTERMANS_KNOTS_P2P_WHITEBIND_PORT="18448"' in kexports
assert "23338:23338" in dcompose
assert "APP_KNETTERMANS_DATUM_GATEWAY_IP" in (root/"knettermans-datum/exports.sh").read_text()
assert "raw.githubusercontent.com/reijnierbruins-coder/umbrel/main/Datum%20Pictogram.jpg" in (root/"knettermans-datum/umbrel-app.yml").read_text()
assert "raw.githubusercontent.com/reijnierbruins-coder/umbrel/main/Knots%20Pictogram%20.jpg" in (root/"knettermans-knots/umbrel-app.yml").read_text()
cfg=json.loads((root/"knettermans-datum/data/settings/datum_gateway_config.json").read_text())
assert cfg["stratum"]["listen_port"]==23338
assert "KNETTERMANS_MAX_HASHRATE_TH_SEC 100.0" in (root/"scripts/patch_datum_source.py").read_text()
for p in (root/"knettermans-knots/exports.sh",root/"knettermans-datum/exports.sh",
          root/"knettermans-knots/hooks/pre-start",root/"knettermans-datum/hooks/pre-start"):
    assert p.exists() and p.stat().st_size>0
print("Validated app-store metadata, app IDs, dependency, port plan and Datum cap patch.")
