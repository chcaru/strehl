"""Prints the rig stack's group times (read-only), relative to the first group."""
import json
import sys

path = sys.argv[1]
t0 = None
for line in open(path, encoding="utf-8"):
    e = json.loads(line)
    ev = e.get("event")
    t = e.get("unix_ms")
    d = e.get("data", {})
    if ev in ("capture_buffered", "error_correction_off", "focus_intent", "highlight_reaction",
              "retake_intent", "error_correction", "run_finished", "finished", "hold_applied",
              "holds_settled", "approach_complete"):
        if ev == "capture_buffered" and t0 is None:
            t0 = t
        rel = "" if t0 is None else f"{(t - t0) / 1000:8.2f}"
        extra = ""
        if ev == "capture_buffered":
            r = d.get("response", {})
            files = r.get("files", [{}])
            extra = f"ordinal={d.get('ordinal')} tier={d.get('tier')} group={files[0].get('group_id')}"
        elif ev == "focus_intent":
            extra = f"ordinal={d.get('ordinal')}"
        else:
            extra = json.dumps(d)[:200]
        print(f"{t} {rel} {ev} {extra}")
