"""Copy a receiver registry's metadata to scratch (lane closeup-cal, after rig day 10).

    python -I copy_registry.py SCAN_JSON OUT_DIR [--only NAME ...]

From `registry_scan.py`'s listing: for each run that exists, its manifest.json,
transfer-receipts.jsonl, events.jsonl and result.json are copied (never a RAW)
into OUT_DIR/runs/<name>/ with their modification times, the folder's time set
as the original's, and OUT_DIR/receiver.runs.json written naming the copies.
Reads the originals only.
"""
import json
import os
import shutil
import sys


def main():
    scan = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    only = set(sys.argv[sys.argv.index("--only") + 1:]) if "--only" in sys.argv else None
    os.makedirs(os.path.join(out, "runs"), exist_ok=True)
    reg = {}
    for r in scan:
        if only is not None and r["name"] not in only:
            continue
        dst = os.path.join(out, "runs", r["name"])
        os.makedirs(dst, exist_ok=True)
        for f in ("manifest.json", "transfer-receipts.jsonl", "events.jsonl", "result.json"):
            src = os.path.join(r["folder"], f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(dst, f))
        st = os.stat(r["folder"])
        os.utime(dst, (st.st_atime, st.st_mtime))
        reg[r["name"]] = {"folder": dst, "compress_raw": True}
    with open(os.path.join(out, "receiver.runs.json"), "w", encoding="utf-8") as f:
        json.dump(reg, f, indent=1)
    print(len(reg), "runs copied")


if __name__ == "__main__":
    main()
