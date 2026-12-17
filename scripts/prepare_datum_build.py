#!/usr/bin/env python3
from pathlib import Path
from PIL import Image
import shutil, sys

repo = Path(sys.argv[1])
pictogram = Path(sys.argv[2])
patch_script = Path(sys.argv[3])
branding = repo/"branding"
branding.mkdir(parents=True,exist_ok=True)
shutil.copy2(pictogram,branding/"datum-pictogram.jpg")
shutil.copy2(patch_script,branding/"patch-datum-source.py")
image = Image.open(pictogram).convert("RGBA")
image.resize((256,256)).save(
    branding/"datum-favicon.ico",format="ICO",
    sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)]
)

dockerfile = repo/"Dockerfile"
text = dockerfile.read_text(encoding="utf-8")
apt_old = "        libcurl4-openssl-dev libjansson-dev libsodium-dev libmicrohttpd-dev \\\n"
apt_new = "        libcurl4-openssl-dev libjansson-dev libsodium-dev libmicrohttpd-dev python3 \\\n"
if text.count(apt_old) != 1:
    raise SystemExit("Unexpected upstream DATUM Dockerfile dependency block")
text = text.replace(apt_old,apt_new,1)
work_old = "WORKDIR /src"
work_new = (
    "WORKDIR /src\n"
    "COPY branding/datum-pictogram.jpg /tmp/knettermans-datum.jpg\n"
    "COPY branding/datum-favicon.ico /tmp/knettermans-datum.ico\n"
    "COPY branding/patch-datum-source.py /tmp/patch-datum-source.py"
)
if text.count(work_old) != 1:
    raise SystemExit("Unexpected upstream DATUM Dockerfile workdir")
text = text.replace(work_old,work_new,1)
checkout_old = " && git checkout -q FETCH_HEAD \\\n"
checkout_new = (
    " && git checkout -q FETCH_HEAD \\\n"
    " && python3 /tmp/patch-datum-source.py /src /tmp/knettermans-datum.jpg /tmp/knettermans-datum.ico \\\n"
)
if text.count(checkout_old) != 1:
    raise SystemExit("Unexpected upstream DATUM Dockerfile source checkout block")
text = text.replace(checkout_old,checkout_new,1)
dockerfile.write_text(text,encoding="utf-8")
