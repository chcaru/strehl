"""Backtest of size-sample rules on the owner's stacks (lane closeup-cal, after rig day 10). Read only.

    python -I backtest.py SCAN_JSON EXTRA_FOLDER ... > backtest.txt

Samples: capture_kind "plan" stacks with result.json, >= 8 RAWs, receipts pairing with the journal, one ISO.
Each target stack (ISO 100) is priced from the stacks taken before it (by folder name's time), for its own RAW
mix (each RAW at its stops below the target's base, the longest shutter), by three rules:
  newest:  the newest earlier stack at the same ISO, linear in stops, held at its darkest x 1.05.
  median5: per needed stop value, the median of the five newest earlier stacks' values (each as `newest`).
  median9: the same over nine.
Prints predicted / stored for each target and a summary.
"""
import json
import math
import statistics
import sys
from pathlib import Path

MARGIN = 1.05


def seconds(code):
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else None


def load(folder):
    folder = Path(folder)
    j = []
    for line in open(folder / "events.jsonl", encoding="utf-8"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("event") == "capture_buffered":
            ex = e["data"].get("exposure") or {}
            for f in e["data"]["response"]["camera_reply"]["files"]:
                j.append((ex.get("iso"), ex.get("shutter"), f.get("bytes")))
    rc = []
    for line in open(folder / "transfer-receipts.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if str(r.get("logical_name", "")).endswith(".ARW") and r.get("ok") is True \
                and r.get("bytes") is not None and r.get("storage_bytes") is not None:
            rc.append((r["logical_name"], r["bytes"], r["storage_bytes"]))
    rc.sort()
    if len(j) != len(rc) or len(rc) < 8 or any(a[2] != b[1] for a, b in zip(j, rc)):
        return None
    isos = {x[0] for x in j}
    if len(isos) != 1 or any(x[1] is None or seconds(x[1]) is None for x in j):
        return None
    by = {}
    for (_, sh, _), (_, _, st) in zip(j, rc):
        by.setdefault(sh, []).append(st)
    longest = max(seconds(s) for s in by)
    pts = sorted((math.log2(longest / seconds(s)), statistics.fmean(v), len(v)) for s, v in by.items())
    return {"name": folder.name, "time": int(folder.name.split("-")[1]), "iso": isos.pop(), "points": pts,
            "stored": sum(x[2] for x in rc)}


def at(pts, d):
    """Linear in stops inside the stored span (within half a stop of its ends); held at the darkest
    with the margin past it."""
    if d <= pts[0][0]:
        return pts[0][1]
    if d > pts[-1][0] + 0.5:
        return pts[-1][1] * MARGIN
    if d >= pts[-1][0]:
        return pts[-1][1]
    for (d0, v0, _), (d1, v1, _) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            return v0 + (v1 - v0) * (d - d0) / (d1 - d0) if d1 > d0 else v0
    return pts[-1][1]


def price(target, sources):
    total = 0.0
    for d, _, n in target["points"]:
        vals = [at(s["points"], d) for s in sources]
        total += statistics.median(vals) * n
    return total


def main():
    scan = json.load(open(sys.argv[1], encoding="utf-8"))
    stacks = []
    for r in scan:
        if r.get("capture_kind") == "plan" and r["result"] and r["raws"] >= 8:
            s = load(r["folder"])
            if s:
                stacks.append(s)
    for extra in sys.argv[2:]:
        s = load(extra)
        if s:
            stacks.append(s)
    stacks.sort(key=lambda s: s["time"])
    rows = {"newest": [], "median5": [], "median9": []}
    for i, t in enumerate(stacks):
        if t["iso"] != 100:
            continue
        older = [s for s in stacks[:i] if s["iso"] == t["iso"]][::-1]
        if not older:
            continue
        line = [t["name"], "base %.1f MB" % (t["points"][0][1] / 1e6)]
        for rule, k in (("newest", 1), ("median5", 5), ("median9", 9)):
            r = price(t, older[:k]) / t["stored"]
            rows[rule].append(r)
            line.append("%s %.3f" % (rule, r))
        print(" | ".join(line))
    for rule, v in rows.items():
        if v:
            err = [abs(x - 1) for x in v]
            print("%s: n %d, median ratio %.3f, min %.3f, max %.3f, median |error| %.3f, worst |error| %.3f" % (
                rule, len(v), statistics.median(v), min(v), max(v), statistics.median(err), max(err)))


if __name__ == "__main__":
    main()
