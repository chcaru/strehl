"""Read-only scan of a receiver's registered runs (lane closeup-cal, after rig day 10).

    python -I registry_scan.py RUNS_JSON OUT_JSON

For each registered run that still exists: when it last changed (as the desktop's
`last_activity` reads it), its files (count and bytes by kind), the manifest's
capture kind, model, RAW format and shots, the receipts' RAW count, stored and
original bytes, encodings, and whether result.json exists. Opens only small
metadata files (manifest, receipts, result); never a RAW; writes only OUT_JSON.
"""
import json
import os
import sys
from pathlib import Path


def mtime(p):
    try:
        return os.stat(p).st_mtime
    except OSError:
        return None


def main():
    runs = json.load(open(sys.argv[1], encoding="utf-8"))
    out = []
    for name, entry in runs.items():
        folder = entry if isinstance(entry, str) else (entry or {}).get("folder")
        if not folder:
            continue
        p = Path(folder.replace("\\\\?\\", "").replace("\\\\?\\", ""))
        if folder.startswith("\\\\?\\"):
            p = Path(folder[4:])
        acts = [mtime(p), mtime(p / "events.jsonl"), mtime(p / "transfer-receipts.jsonl")]
        acts = [a for a in acts if a is not None]
        if not acts:
            continue
        files = {}
        try:
            for f in os.scandir(p):
                if f.is_file():
                    kind = "straw" if f.name.endswith(".straw") else ("arw" if f.name.endswith(".ARW") else f.name)
                    c, b = files.get(kind, (0, 0))
                    files[kind] = (c + 1, b + f.stat().st_size)
        except OSError:
            pass
        rec = {"name": name, "folder": str(p), "last_activity": max(acts), "files": files,
               "result": (p / "result.json").is_file()}
        try:
            m = json.load(open(p / "manifest.json", encoding="utf-8"))
            rec["capture_kind"] = m.get("capture_kind")
            rec["model"] = (m.get("initial_status") or {}).get("model")
            rec["raw_format"] = m.get("raw_format")
            rec["shots"] = m.get("pixel_shift_shots")
            rec["positions"] = len(m.get("focus_positions") or [])
            rec["manifest_keys"] = sorted(m.keys())[:60]
        except (OSError, ValueError):
            rec["manifest"] = None
        n = st = og = 0
        enc = {}
        try:
            for line in open(p / "transfer-receipts.jsonl", encoding="utf-8"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if not str(r.get("logical_name", "")).endswith(".ARW") or r.get("ok") is not True:
                    continue
                if r.get("bytes") is None or r.get("storage_bytes") is None:
                    continue
                n += 1
                st += r["storage_bytes"]
                og += r["bytes"]
                e = r.get("storage_encoding")
                enc[e] = enc.get(e, 0) + 1
        except OSError:
            pass
        rec.update(raws=n, stored=st, original=og, encodings=enc,
                   stored_per_raw=(st // n if n else None), original_per_raw=(og // n if n else None))
        out.append(rec)
    out.sort(key=lambda r: -r["last_activity"])
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), indent=1)
    print(len(runs), "registered,", len(out), "exist")


if __name__ == "__main__":
    main()
