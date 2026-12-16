"""Timing lane: table of WORK/timing.json (d6-gainmap-timing.md). usage: python -I summarise.py timing.json"""
import json
import statistics
import sys
from pathlib import Path

r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
cells = r["cells"]
print("exe", r["header"]["exe"], r["header"]["exe_sha256"], "started", r["header"]["started"])
print("complete", sum(c["complete"] for c in cells), "of", len(r["header"]["plan"]), "stops", r.get("stops"))
GB = 1e9
rows = {}
for size in ("full", "web"):
    for photo in ("harlequin", "moth"):
        for arm in ("both", "hdr", "sdr"):
            cs = [c for c in cells if (c["photograph"], c["size"], c["arm"]) == (photo, size, arm) and c["complete"]]
            w = sorted(c["wall_s"] for c in cs)
            m = [c["memory"] for c in cs]
            shas = {c["sha"] for c in cs}
            rows[(size, photo, arm)] = statistics.median(w)
            print(f"| {size} | {photo} | {arm} | {len(cs)} | {statistics.median(w):.2f} | {w[0]:.2f} to {w[-1]:.2f} | "
                  f"{max(x['private_max'] for x in m) / GB:.2f} | {max(x['private_rise'] for x in m) / GB:.2f} | "
                  f"{max(x['ws_max'] for x in m) / GB:.2f} | {max(x['ws_rise'] for x in m) / GB:.2f} | "
                  f"{cs[0]['bytes']:,} | {len(shas)} | "
                  f"{min(x['samples'] for x in m)} | {max(c['load']['cpu_percent'] for c in cs):.1f} | "
                  f"{min(c['load']['free_memory_gb'] for c in cs):.1f} |")
print()
for size in ("full", "web"):
    for photo in ("harlequin", "moth"):
        b, h, s = (rows[(size, photo, a)] for a in ("both", "hdr", "sdr"))
        print(f"| {size} | {photo} | +{b - s:.2f} s ({b / s:.2f}x) | +{b - h:.2f} s ({b / h:.2f}x) | "
              f"{b - (s + h):+.2f} s ({b / (s + h):.2f}x) |")
print()
idle = sorted({c["idle"] for c in cells})
print("idle first", cells[0]["idle"], "last", cells[-1]["idle"])
print("min idle_s", min(float(c["idle"].split()[0].split("=")[1].replace(",", "")) for c in cells))
print("cpu_load values", sorted(int(c["idle"].split()[2].split("=")[1]) for c in cells))
print("host cpu % before runs", sorted(c["load"]["cpu_percent"] for c in cells))
print("closes", {c["close"].split(";")[1].strip()[:30] for c in cells})
