"""Build a product-form capture folder holding every k-th plane of a product capture, with each kept
plane's highlight groups (qh-capture, second pass, task 2: what the fold loses at step 34 or 51).

Kept planes: ordinals 0, k, 2k, ... of the source run. Their groups' archived RAWs are COPIED into (no links into the read-only corpus, rule sheet 2026-12-19)
the new folder (scratch, same volume; nothing is written into the source) under new ordinal names
frame-NNNNNN.ARW.straw, in the source's order. events.jsonl keeps the run's header events and, for each
kept plane, its focus, exposure and capture events with the ordinal, and each file's name and plane in the
response's file list, renumbered; transfer-receipts.jsonl
binds each new name to its file's recorded sha256 and bytes; manifest.json gets the kept focus positions,
plan.step = k x step, plan.highlight.every = the spacing of the kept ladder planes, and the counts.

Usage: python -I subset-offset.py <source run> <k> <out dir> [<offset>]

Review of qf-step34: the lane's subset.py with an offset, so that the odd planes (offset 1) can be kept.
On night 11 the odd planes carry no highlight groups; the plan's highlight entry is then removed.
"""
import json
import os
import shutil
import sys
from pathlib import Path

src, k, out = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
off = int(sys.argv[4]) if len(sys.argv) > 4 else 0
out.mkdir(parents=True, exist_ok=False)
ev = [json.loads(l) for l in (src / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
rec = [json.loads(l) for l in (src / "transfer-receipts.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
by_name = {r["logical_name"]: r for r in rec}
man = json.loads((src / "manifest.json").read_text(encoding="utf-8"))

PER_GROUP = ("focus_intent", "focus_complete", "exposure_intent", "exposure_complete", "capture_intent",
             "capture_buffered", "highlight_reaction", "check_awaited", "error_correction")
header, body = [], []
seen_group = False
for e in ev:
    o = e.get("data", {}).get("ordinal")
    if e["event"] in PER_GROUP and o is not None:
        seen_group = True
        body.append(e)
    elif not seen_group:
        header.append(e)
    elif e["event"] in ("finished",):
        body.append(e)

src_frame = 0
new_frame = 0
kept_events = []
kept_ordinals = []
ladder_kept = []
new_receipts = [by_name[n] for n in ("manifest.json", "events.jsonl") if n in by_name]
for e in body:
    d = e.get("data", {})
    o = d.get("ordinal")
    if e["event"] == "finished":
        kept_events.append(e)
        continue
    keep = o >= off and (o - off) % k == 0
    j = (o - off) // k
    if e["event"] == "capture_buffered":
        files = d["response"]["camera_reply"]["files"] if "camera_reply" in d["response"] else d["response"]["files"]
        n = len(files)
        if keep:
            for i in range(n):
                name = "frame-%06d.ARW" % (src_frame + i + 1)
                new = "frame-%06d.ARW" % (new_frame + i + 1)
                shutil.copy2(src / (name + ".straw"), out / (new + ".straw"))
                r = dict(by_name[name])
                r["logical_name"] = new
                r["path"] = str(out / (new + ".straw"))
                new_receipts.append(r)
            new_frame += n
            if d.get("tier") == "highlight" and j not in ladder_kept:
                ladder_kept.append(j)
            if j not in kept_ordinals:
                kept_ordinals.append(j)
        src_frame += n
    if keep:
        e2 = json.loads(json.dumps(e))
        e2["data"]["ordinal"] = j
        if e["event"] == "capture_buffered":
            # The response's own file list binds each RAW to its name and plane (1-based).
            for i, f in enumerate(e2["data"]["response"].get("files", [])):
                f["name"] = "frame-%06d.ARW" % (new_frame - n + i + 1)
                f["plane"] = j + 1
        kept_events.append(e2)

positions = [p for i, p in enumerate(man["focus_positions"]) if i >= off and (i - off) % k == 0]
plan = man["plan"]
plan["step"] = plan["step"] * k
plan["start"] = positions[0]
plan["end"] = positions[-1]
if "highlight" in plan and not ladder_kept:
    del plan["highlight"]
elif "highlight" in plan and len(ladder_kept) > 1:
    plan["highlight"]["every"] = ladder_kept[1] - ladder_kept[0]
man["focus_positions"] = positions
man["planned_planes"] = len(positions)
man["planned_raws"] = new_frame
man["subset_note"] = f"qf-review-step34 subset: every {k}th plane from plane {off} of {src.name}"
(out / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
with (out / "events.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
    for e in header + kept_events:
        fh.write(json.dumps(e) + "\n")
with (out / "transfer-receipts.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
    for r in new_receipts:
        fh.write(json.dumps(r) + "\n")
if (src / "result.json").exists():
    (out / "result.json").write_text((src / "result.json").read_text(encoding="utf-8"), encoding="utf-8")
print(f"kept {len(positions)} planes ({len(kept_ordinals)} with groups), {new_frame} RAWs, ladder planes {ladder_kept[:6]}..., "
      f"step {plan['step']}, every {plan.get('highlight', {}).get('every')}")
