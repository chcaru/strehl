"""Receipt saved time against its group's capture_buffered time (read only)."""
import json
import sys
from pathlib import Path

for folder in sys.argv[1:]:
    folder = Path(folder)
    rec = []
    for line in open(folder / "transfer-receipts.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if str(r.get("logical_name", "")).endswith(".ARW") and r.get("ok"):
            rec.append(r)
    rec.sort(key=lambda r: r["logical_name"])
    groups = []
    for line in open(folder / "events.jsonl", encoding="utf-8"):
        e = json.loads(line)
        if e.get("event") == "capture_buffered":
            for f in e["data"]["response"]["camera_reply"]["files"]:
                groups.append((e["unix_ms"], len(groups)))
    d = [r["saved_unix_ms"] - g[0] for r, g in zip(rec, groups)]
    # next group's time: a frame must be saved before the group after next is buffered?
    print(folder.name, len(rec), len(groups), "saved-buffered min %d max %d ms" % (min(d), max(d)))
    # what a swap of two neighbouring groups would give
    gt = []
    for line in open(folder / "events.jsonl", encoding="utf-8"):
        e = json.loads(line)
        if e.get("event") == "capture_buffered":
            gt.append((e["unix_ms"], len(e["data"]["response"]["camera_reply"]["files"])))
    print("  groups", len(gt), "first gaps", [gt[i + 1][0] - gt[i][0] for i in range(5)])
