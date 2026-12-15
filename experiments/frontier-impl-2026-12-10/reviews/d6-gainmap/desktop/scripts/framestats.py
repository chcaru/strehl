"""Review: per-frame work from the two frame traces (switch unset / on): update time (update_end - begin), frame out
(gpu_done - begin), and the interval between frame beginnings, over the pan phase and over the idle frames before
it. One run each; a before/after of the same build, not a performance timing."""
import json
import sys
from pathlib import Path

work = Path(sys.argv[1])
res = {}
for label in ("off", "on"):
    t = json.loads((work / f"frame-trace-{label}.json").read_text())
    recs = t.get("records") or t.get("frames") or []
    rows = [r for r in recs if isinstance(r, dict) and isinstance(r.get("begin_ms"), (int, float))]

    def stats(v):
        v = sorted(v)
        return {"n": len(v), "p50": round(v[len(v) // 2], 3), "p95": round(v[int(len(v) * 0.95)], 3), "max": round(v[-1], 3)} if v else None

    upd = [r["update_end_ms"] - r["begin_ms"] for r in rows if isinstance(r.get("update_end_ms"), (int, float))]
    out = [r["gpu_done_ms"] - r["begin_ms"] for r in rows if isinstance(r.get("gpu_done_ms"), (int, float)) and r["gpu_done_ms"] > 0]
    begins = [r["begin_ms"] for r in rows]
    gaps = [b - a for a, b in zip(begins, begins[1:])]
    res[label] = {"frames": len(rows), "update_ms": stats(upd), "frame_out_ms": stats(out), "interval_ms": stats(gaps)}
print(json.dumps(res, indent=1))
(work / "report-framestats.json").write_text(json.dumps(res, indent=2))
