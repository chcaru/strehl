"""Summarise the size runs (drive.py records, read only): the strip, the Depth table's figures, the footer, the
run the desktop priced from, and the state-read gaps.

    python -I desk_sizes.py RECORD.json ...
"""
import json
import sys


def strings(v, out):
    if isinstance(v, str):
        out.append(v)
    elif isinstance(v, list):
        for x in v:
            strings(x, out)
    elif isinstance(v, dict):
        for x in v.values():
            strings(x, out)
    return out


for path in sys.argv[1:]:
    r = json.load(open(path, encoding="utf-8"))
    pv = r.get("plan_view") or {}
    words = strings(pv, [])
    strip = [w for w in words if "planes" in w and "RAWs" in w]
    gb = [w for w in words if " GB" in w and len(w) < 200]
    print("==", r["name"])
    print("  strip:", strip[:2])
    print("  GB words:", gb[:8])
    print("  stored_raws:", [(x.get("folder", "")[-26:], x.get("raws"), x.get("stored")) for x in r.get("stored_raws") or []])
    print("  size_samples:", [(x.get("folder", "")[-26:], x.get("iso"), x.get("raws"), x.get("stored")) for x in r.get("size_samples") or []])
    print("  host:", r.get("host_figures"), " state reads:", r.get("state_reads"))
