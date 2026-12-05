"""Index a capture run: one row per file (frame, plane ordinal, focus, shutter code, group, member, time).

usage: index_run.py <run_dir> <out.json>
"""
import json
import sys

run, out = sys.argv[1], sys.argv[2]
ev = [json.loads(l) for l in open(f"{run}/events.jsonl")]
rows = []
first = True
last_exposure = None
for e in ev:
    k = e["event"]
    d = e["data"]
    if k == "exposure_complete":
        last_exposure = d
    if k == "capture_buffered":
        if first:
            first = False
            dd = json.loads(json.dumps(d))
            dd.get("response", {}).pop("camera_status", None)
            print(json.dumps(dd, indent=1)[:3500])
        exp = d.get("exposure", {})
        resp = d.get("response", {})
        files = resp.get("camera_reply", {}).get("files", [])
        saved = d.get("files") or resp.get("files") or []
        for i, f in enumerate(files):
            rows.append({
                "ordinal": d.get("ordinal"),
                "shutter": exp.get("shutter"),
                "iso": exp.get("iso"),
                "focus": f.get("focus"),
                "group": f.get("group_id"),
                "member": f.get("member_index"),
                "camera_name": f.get("camera_name"),
                "unix_ms": e["unix_ms"],
                "seq": e["sequence"],
                "keys": sorted(d.keys()),
            })
json.dump(rows, open(out, "w"), indent=0)
print(len(rows), "files")
