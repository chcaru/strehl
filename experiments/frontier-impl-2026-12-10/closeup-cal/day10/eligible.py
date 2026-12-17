"""Which registered runs are eligible size samples, and what each stored by ISO and shutter (read only).

    python -I eligible.py SCAN_JSON

A sample: capture_kind "plan", result.json present, at least 8 RAW receipts pairing with the journal's
capture_buffered files by order and original size. Printed newest first with its ISOs and mean stored
bytes per RAW at each shutter.
"""
import json
import sys
from pathlib import Path


def journal(folder):
    files = []
    for line in open(Path(folder) / "events.jsonl", encoding="utf-8"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("event") != "capture_buffered":
            continue
        d = e["data"]
        ex = d.get("exposure") or {}
        for f in d["response"]["camera_reply"]["files"]:
            files.append((ex.get("iso"), ex.get("shutter"), f.get("bytes")))
    return files


def receipts(folder):
    out = []
    for line in open(Path(folder) / "transfer-receipts.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if str(r.get("logical_name", "")).endswith(".ARW") and r.get("ok") is True \
                and r.get("bytes") is not None and r.get("storage_bytes") is not None:
            out.append((r["logical_name"], r["bytes"], r["storage_bytes"]))
    return sorted(out)


for r in json.load(open(sys.argv[1], encoding="utf-8")):
    if r.get("capture_kind") != "plan" or not r["result"] or r["raws"] < 8:
        continue
    j, rc = journal(r["folder"]), receipts(r["folder"])
    paired = len(j) == len(rc) and all(a[2] == b[1] for a, b in zip(j, rc))
    by = {}
    for (iso, sh, _), (_, _, st) in zip(j, rc):
        by.setdefault((iso, sh), []).append(st)
    print(r["name"], "raws", len(rc), "paired", paired, "isos", sorted({k[0] for k in by}),
          {"%s/%s" % k: round(sum(v) / len(v) / 1e6, 1) for k, v in sorted(by.items(), key=lambda kv: -(kv[0][1] or 0))})
