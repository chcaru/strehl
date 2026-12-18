"""Where a plane's time goes, from a capture's host journal (qh-capture, second pass, task 2), and the
lamp's plug readings logged with each group (task 4).

Reads `events.jsonl` only. For every group: its shutter, the focus move before it (intent to complete),
the capture (intent to buffered), each member's ready time inside the group, and the lamp's plug power
and voltage written with `capture_buffered`. Prints the per-plane budget and writes a TSV of groups.

Usage: python -I timeline.py <run folder> <out.tsv>
"""
import json
import sys
from pathlib import Path
from statistics import median

run, out = Path(sys.argv[1]), Path(sys.argv[2])
ev = [json.loads(l) for l in (run / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
SHUT = {5242890: 8.0, 851978: 1.3, 65544: 0.125, 1310730: 2.0, 655370: 1.0}


def shutter_s(code):
    if code in SHUT:
        return SHUT[code]
    num, den = code >> 16, code & 0xFFFF
    return num / den if den else float("nan")


groups = []
cur_exposure = None
focus_t = None
focus_dur = None
cap_t = None
for e in ev:
    k, d, t = e["event"], e.get("data", {}), e["unix_ms"] / 1000
    if k == "focus_intent":
        focus_t = t
    elif k == "focus_complete":
        focus_dur = t - focus_t if focus_t else None
        settle = d.get("response", {}).get("settle_ms")
        focus_done = t
    elif k == "capture_intent":
        cap_t = t
    elif k == "capture_buffered":
        r = d.get("response", {}).get("camera_reply", {})
        files = r.get("files", [])
        exp = d.get("exposure", {})
        lamp = d.get("lamp") or {}
        groups.append({
            "t_intent": cap_t, "t_buffered": t, "dur": t - cap_t if cap_t else None,
            "shutter": shutter_s(exp.get("shutter", 0)), "iso": exp.get("iso"),
            "focus": files[0].get("focus") if files else None,
            "member_ready_s": [f.get("seconds") for f in files],
            "group_s": r.get("seconds"),
            "focus_move_s": focus_dur, "settle_ms": settle,
            "watts": lamp.get("watts"), "volts": lamp.get("voltage"), "lamp_age_s": lamp.get("reading_age_s"),
        })
        focus_dur = None
first, last = groups[0]["t_intent"], groups[-1]["t_buffered"]
planes = sorted({g["focus"] for g in groups})
print(f"run {run.name}: {len(groups)} groups, {len(planes)} planes, {last - first:.0f} s from first intent to last buffered")
print(f"  {(last - first) / len(planes):.1f} s a plane (first intent to last buffered)")
by = {}
for g in groups:
    by.setdefault(g["shutter"], []).append(g)
total_cap = 0.0
for s, gs in sorted(by.items(), reverse=True):
    durs = [g["dur"] for g in gs if g["dur"]]
    gsec = [g["group_s"] for g in gs if g["group_s"]]
    total_cap += sum(durs)
    gaps = []
    for g in gs:
        m = [x for x in g["member_ready_s"] if x is not None]
        gaps += [b - a for a, b in zip(m, m[1:])]
    print(f"  shutter {s:g} s: {len(gs)} groups; capture intent to buffered median {median(durs):.2f} s "
          f"(sum {sum(durs):.0f} s); camera group {median(gsec):.2f} s; open shutter {4 * s:.2f} s; "
          f"gap between members median {median(gaps) if gaps else float('nan'):.3f} s")
moves = [g["focus_move_s"] for g in groups if g["focus_move_s"] is not None]
print(f"  focus moves: {len(moves)}, median {median(moves):.2f} s, sum {sum(moves):.0f} s")
other = (last - first) - total_cap - sum(moves)
print(f"  the rest (journal, checks, hand-over between groups): {other:.0f} s, {other / len(planes):.1f} s a plane")
w = [g["watts"] for g in groups if g["watts"]]
v = [g["volts"] for g in groups if g["volts"]]
if w:
    print(f"  lamp plug: {min(w):.1f} to {max(w):.1f} W (median {median(w):.1f}); {min(v):.1f} to {max(v):.1f} V")
cols = ["i", "t_intent", "dur", "shutter", "iso", "focus", "group_s", "focus_move_s", "settle_ms", "watts", "volts",
        "lamp_age_s", "member_ready_s"]
with out.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("\t".join(cols) + "\n")
    for i, g in enumerate(groups):
        g["i"] = i
        fh.write("\t".join(str(g.get(c)) for c in cols) + "\n")
