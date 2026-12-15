"""Review of the d6-gainmap desktop work: frame timing of the Export station, switch unset against switch on, through
the offscreen screenshot's scripted input (`--input-script`, `--frame-trace`): an idle settle, then a short pan
over the preview, on the export route with the "Both in one file" preset selected (its line drawn). Not a
performance timing: frame times of the same build with and without the switch, one run each, same machine state.

usage: python -I frames.py NEW_EXE WORK
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rdesk import Desk  # noqa: E402

new, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
script = work / "input-script.json"
script.write_text(json.dumps({"schema": 1, "settle_ms": 2000, "phases": [
    {"name": "idle-then-pan", "kind": "pan", "target": "photo", "steps": 120, "interval_ms": 16.7, "radius": 0.15}]}))
out = {}
for on in (False, True):
    label = "on" if on else "off"
    d = Desk(new, work, on, f"frames-{label}")
    trace = work / f"frame-trace-{label}.json"
    out[label] = d.screenshot(work / "pictures" / f"frames-{label}.png",
                              extra=("--input-script", str(script), "--frame-trace", str(trace)))
    if trace.exists():
        t = json.loads(trace.read_text())
        recs = t.get("records") or t.get("frames") or []
        def col(name):
            return [r[name] for r in recs if isinstance(r, dict) and isinstance(r.get(name), (int, float))]
        keys = sorted({k for r in recs if isinstance(r, dict) for k in r})
        out[label + "_keys"] = keys
        for k in keys:
            v = col(k)
            if v and ('ms' in k or 'dur' in k):
                v = sorted(v)
                out[f"{label}_{k}"] = {"n": len(v), "p50": v[len(v) // 2], "p95": v[int(len(v) * 0.95)], "max": v[-1]}
print(json.dumps(out, indent=1)[:4000])
(work / "report-frames.json").write_text(json.dumps(out, indent=2))
