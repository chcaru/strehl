"""Stored size per RAW by kind for capture folders (read only).

Usage: python -I stored_sizes.py <run folder> [<run folder> ...] > out.json

Reads `transfer-receipts.jsonl` (bytes, storage_bytes per RAW) and
`events.jsonl` (`capture_buffered`: the files of each group in order, with
the group's exposure and tier). Receipts are matched to the journal's files
in order and checked by original byte count. Opens nothing else; writes
nothing beside the folders.
"""
import json
import statistics
import sys
from pathlib import Path


def load_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def summary(v):
    if not v:
        return None
    v = sorted(v)
    return {
        "n": len(v),
        "mean": statistics.fmean(v),
        "median": statistics.median(v),
        "min": v[0],
        "max": v[-1],
        "p95": v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))],
        "sum": sum(v),
    }


def run(folder):
    folder = Path(folder)
    receipts = [
        r
        for r in load_jsonl(folder / "transfer-receipts.jsonl")
        if str(r.get("logical_name", "")).endswith(".ARW") and r.get("ok") is True
    ]
    receipts.sort(key=lambda r: r["logical_name"])
    files = []
    tiers = {}
    for e in load_jsonl(folder / "events.jsonl"):
        if e.get("event") != "capture_buffered":
            continue
        d = e["data"]
        shutter = (d.get("exposure") or {}).get("shutter")
        iso = (d.get("exposure") or {}).get("iso")
        tier = d.get("tier")
        tiers[json.dumps(tier, sort_keys=True)] = tiers.get(json.dumps(tier, sort_keys=True), 0) + 1
        for f in d["response"]["camera_reply"]["files"]:
            files.append({"bytes": f["bytes"], "shutter": shutter, "iso": iso, "tier": tier})
    matched = len(receipts) == len(files) and all(
        r["bytes"] == f["bytes"] for r, f in zip(receipts, files)
    )
    by = {}
    for r, f in zip(receipts, files):
        key = "shutter %s" % f["shutter"]
        by.setdefault(key, []).append(r["storage_bytes"])
    # Folder contents, as the disk holds them.
    disk = sum(p.stat().st_size for p in folder.iterdir() if p.is_file())
    stored = [r["storage_bytes"] for r in receipts]
    return {
        "folder": str(folder),
        "raws": len(receipts),
        "journal_files": len(files),
        "matched_in_order_by_bytes": matched,
        "encodings": sorted({r.get("storage_encoding") for r in receipts}),
        "tiers": tiers,
        "folder_bytes": disk,
        "stored": summary(stored),
        "original": summary([r["bytes"] for r in receipts]),
        "stored_by_shutter": {k: summary(v) for k, v in sorted(by.items())},
    }


if __name__ == "__main__":
    print(json.dumps([run(a) for a in sys.argv[1:]], indent=1))
