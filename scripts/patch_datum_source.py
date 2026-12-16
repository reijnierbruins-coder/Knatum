#!/usr/bin/env python3
from pathlib import Path
import base64, re, shutil, sys

root = Path(sys.argv[1])
pictogram = Path(sys.argv[2])
favicon = Path(sys.argv[3])
encoded = base64.b64encode(pictogram.read_bytes()).decode("ascii")
logo = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800">'
    f'<image href="data:image/jpeg;base64,{encoded}" width="800" height="800" '
    'preserveAspectRatio="xMidYMid meet"/></svg>\n'
)
icons = root/"www/assets/icons"
icons.mkdir(parents=True,exist_ok=True)
(icons/"datum_logo.svg").write_text(logo,encoding="utf-8")
shutil.copy2(favicon,icons/"favicon.ico")

# Replace only visible page branding; DATUM protocol/config identifiers stay intact.
for page in (root/"www").rglob("*.html"):
    text = page.read_text(encoding="utf-8")
    text = text.replace("<title>DATUM Gateway Status</title>", "<title>Knettermans Datum</title>")
    text = text.replace("<title>DATUM Gateway Configuration</title>", "<title>Knettermans Datum Configuration</title>")
    text = text.replace('alt="(DATUM Logo)"', 'alt="Knettermans Datum"')
    text = re.sub(
        r'>\s*DATUM\s*<span>GATEWAY</span></h1>',
        '> Knettermans <span>DATUM</span></h1>',
        text
    )
    page.write_text(text,encoding="utf-8")

header = Path(root/"src/datum_stratum.h")
h = header.read_text(encoding="utf-8")
marker = "typedef struct {\n\tuint32_t sid, sid_inv;"
if h.count(marker) != 1:
    raise SystemExit("Could not uniquely locate DATUM miner structure for capacity flag")
h = h.replace(marker, "typedef struct {\n\tbool knettermans_cap_pending;\n\tuint32_t sid, sid_inv;", 1)
header.write_text(h,encoding="utf-8")

source = Path(root/"src/datum_stratum.c")
c = source.read_text(encoding="utf-8")
include_marker = "#include <pthread.h>"
if c.count(include_marker) != 1:
    raise SystemExit("Could not uniquely locate pthread include")
c = c.replace(include_marker, include_marker+"\n\n#define KNETTERMANS_MAX_HASHRATE_TH_SEC 100.0", 1)

connect_marker = (
    "\t// set initial connection time\n"
    "\t// if this is the first client on the thread, we won't have a loop_tsms yet\n"
    "\tif (m->sdata->loop_tsms > 0) {\n"
    "\t\tm->connect_tsms = m->sdata->loop_tsms;\n"
    "\t} else {\n"
    "\t\tm->connect_tsms = current_time_millis();\n"
    "\t}\n"
)
if c.count(connect_marker) != 1:
    raise SystemExit("Could not uniquely locate new-client connection timestamp block")
connect_add = connect_marker + (
    "\n\t// Knettermans admission control: reject immediately if the fleet is already full.\n"
    "\tm->knettermans_cap_pending = true;\n"
    "\tif (datum_stratum_v1_est_total_th_sec() >= KNETTERMANS_MAX_HASHRATE_TH_SEC) {\n"
    "\t\tDLOG_WARN(\"Knettermans Datum 100 TH/s capacity reached; rejecting a new miner connection.\");\n"
    "\t\tc->kill_request = true;\n"
    "\t\tif (c->datum_thread) c->datum_thread->has_client_kill_request = true;\n"
    "\t}\n"
)
c = c.replace(connect_marker,connect_add,1)

stats_end = "\n}\n\nbool stratum_get_job("
if c.count(stats_end) != 1:
    raise SystemExit("Could not uniquely locate accepted-share statistics function end")
capacity_fn = (
    "\n}\n\n"
    "static void knettermans_enforce_hashrate_cap(T_DATUM_CLIENT_DATA *c) {\n"
    "\tT_DATUM_MINER_DATA * const m = c->app_client_data;\n"
    "\tif (!m->knettermans_cap_pending) return;\n"
    "\tuint64_t now = current_time_millis();\n"
    "\tif (now > m->connect_tsms && (now - m->connect_tsms) > 180000) {\n"
    "\t\tm->knettermans_cap_pending = false;\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tif (m->stats.last_swap_ms == 0) return;\n"
    "\tdouble total = datum_stratum_v1_est_total_th_sec();\n"
    "\tif (total > KNETTERMANS_MAX_HASHRATE_TH_SEC) {\n"
    "\t\tDLOG_WARN(\"Knettermans Datum capacity exceeded: %.2f TH/s over 100 TH/s; disconnecting newly connected miner.\", total);\n"
    "\t\tc->kill_request = true;\n"
    "\t\tif (c->datum_thread) c->datum_thread->has_client_kill_request = true;\n"
    "\t}\n"
    "}\n"
    "\n"
    "// CAUTION: modname MUST be part of username_s following a tilde"
)
c = c.replace(stats_end,capacity_fn + "\n\nbool stratum_get_job(",1)

call_marker = "\tstratum_update_miner_stats_accepted(c, credit_diff);"
if c.count(call_marker) != 1:
    raise SystemExit("Could not uniquely locate accepted-share update call")
c = c.replace(call_marker, call_marker+"\n\tknettermans_enforce_hashrate_cap(c);", 1)
source.write_text(c,encoding="utf-8")
