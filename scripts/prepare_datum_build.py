#!/usr/bin/env python3
from pathlib import Path
from PIL import Image
import shutil, sys

repo = Path(sys.argv[1])
pictogram = Path(sys.argv[2])
patch_script = Path(sys.argv[3])
gateway = repo / "datum-gateway"
if not (gateway / "src/datum_gateway.c").is_file():
    raise SystemExit("The pinned local DATUM gateway source is missing from datum-gateway/")

branding = repo / "branding"
branding.mkdir(parents=True, exist_ok=True)
shutil.copy2(pictogram, branding / "datum-pictogram.jpg")
shutil.copy2(patch_script, branding / "patch-datum-source.py")
image = Image.open(pictogram).convert("RGBA")
image.resize((256, 256)).save(
    branding / "datum-favicon.ico",
    format="ICO",
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)

dockerfile = repo / "Dockerfile"
text = dockerfile.read_text(encoding="utf-8")

apt_old = (
    "        build-essential cmake pkgconf git ca-certificates \\\n"
    "        libcurl4-openssl-dev libjansson-dev libsodium-dev libmicrohttpd-dev \\\n"
)
apt_new = (
    "        build-essential cmake pkgconf ca-certificates \\\n"
    "        libcurl4-openssl-dev libjansson-dev libsodium-dev libmicrohttpd-dev python3 \\\n"
)
if text.count(apt_old) != 1:
    raise SystemExit("Unexpected upstream DATUM Dockerfile dependency block")
text = text.replace(apt_old, apt_new, 1)

work_old = "WORKDIR /src"
work_new = (
    "WORKDIR /src\n"
    "COPY branding/datum-pictogram.jpg /tmp/knettermans-datum.jpg\n"
    "COPY branding/datum-favicon.ico /tmp/knettermans-datum.ico\n"
    "COPY branding/patch-datum-source.py /tmp/patch-datum-source.py"
)
if text.count(work_old) != 1:
    raise SystemExit("Unexpected upstream DATUM Dockerfile workdir")
text = text.replace(work_old, work_new, 1)

arg_old = (
    "ARG DATUM_REPO=https://github.com/paulscode/datum_gateway.git\n"
    "ARG DATUM_REF=4e05599a615a052b99de61965508530c18c4ac55"
)
arg_new = "ARG DATUM_REF=4e05599a615a052b99de61965508530c18c4ac55"
if text.count(arg_old) != 1:
    raise SystemExit("Unexpected DATUM upstream repository pin")
text = text.replace(arg_old, arg_new, 1)

checkout_old = (
    "RUN git init -q \\\n"
    " && git remote add origin \"$DATUM_REPO\" \\\n"
    " && git fetch -q --depth 1 origin \"$DATUM_REF\" \\\n"
    " && git checkout -q FETCH_HEAD \\\n"
    " && git rev-parse HEAD > /src/PINNED_COMMIT"
)
checkout_new = (
    "COPY datum-gateway/ /src/\n"
    "RUN echo \"$DATUM_REF\" > /src/PINNED_COMMIT \\\n"
    " && python3 /tmp/patch-datum-source.py /src /tmp/knettermans-datum.jpg /tmp/knettermans-datum.ico"
)
if text.count(checkout_old) != 1:
    raise SystemExit("Unexpected DATUM source checkout block; refusing to build from a different recipe")
text = text.replace(checkout_old, checkout_new, 1)
dockerfile.write_text(text, encoding="utf-8")
