#!/usr/bin/env python3
from pathlib import Path
import base64, json, re, sys
from PIL import Image

root = Path(sys.argv[1])
pictogram = Path(sys.argv[2])
image = Image.open(pictogram).convert("RGBA")
resampling = getattr(Image, "Resampling", Image).LANCZOS
encoded = base64.b64encode(pictogram.read_bytes()).decode("ascii")
svg = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800">'
    f'<image href="data:image/jpeg;base64,{encoded}" width="800" height="800" '
    'preserveAspectRatio="xMidYMid meet"/></svg>\n'
)
for rel in ("apps/ui/src/assets/logo.svg", "apps/ui/src/assets/umbrel-logo.svg"):
    target = root / rel
    if not target.exists():
        raise SystemExit(f"Expected upstream logo not found: {target}")
    target.write_text(svg, encoding="utf-8")

fav = root / "apps/ui/public/favicons"
fav.mkdir(parents=True, exist_ok=True)
for name, size in {
    "android-chrome-192x192.png":192, "android-chrome-256x256.png":256,
    "android-chrome-512x512.png":512, "apple-touch-icon-57x57.png":57,
    "favicon-16x16.png":16, "favicon-32x32.png":32
}.items():
    image.resize((size,size),resampling).save(fav/name,format="PNG")
image.resize((256,256),resampling).save(
    fav/"favicon.ico",format="ICO",sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)]
)
(fav/"favicon.svg").write_text(svg,encoding="utf-8")
image.resize((180,180),resampling).save(fav/"apple-touch-icon.png",format="PNG")

index = root / "apps/ui/index.html"
html = index.read_text(encoding="utf-8")
html = html.replace("Bitcoin Node (BLAKE2b)", "Knettermans Knots")
index.write_text(html,encoding="utf-8")

for path in (root/"apps/ui").rglob("*"):
    if not path.is_file() or path.suffix.lower() not in {".ts",".tsx",".html",".json"}:
        continue
    text = path.read_text(encoding="utf-8")
    text = text.replace("Bitcoin Knots", "Knettermans Knots")
    text = text.replace("Bitcoin Node (BLAKE2b)", "Knettermans Knots")
    text = text.replace("Bitcoin Node", "Knettermans Node")
    text = text.replace("Bitcoin node", "Knettermans node")
    path.write_text(text,encoding="utf-8")

webmanifest = fav / "manifest.webmanifest"
if webmanifest.exists():
    data = json.loads(webmanifest.read_text(encoding="utf-8"))
    data["name"] = "Knettermans Knots"
    data["short_name"] = "Knots"
    webmanifest.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
