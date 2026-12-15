import json, sys, time
from pathlib import Path
sys.path.insert(0, r"C:\strehl-scratch\impl\wt\review-spot\experiments\frontier-impl-2026-12-10\reviews\spot-tool")
import restack
real = restack.env_for
restack.env_for = lambda w: dict(real(w), STREHL_REVIEW_QUEUE_START="1")
exe, work = Path("strehl-ui-hook.exe").resolve(), Path("qs").resolve()
_, r = restack.snapshot(exe, work)
print("before: busy", r["busy"]["stack"], "photo", (r.get("photo") or {}).get("source"), "crop", r["development"].get("crop"), "heals", len(r["development"].get("heals", [])))
prev = (r.get("photo") or {}).get("source")
restack.call(exe, work, {"operation": "start_stack"})
for _ in range(60):
    _, r = restack.snapshot(exe, work)
    if r["busy"]["stack"]:
        break
    time.sleep(1)
print("during: busy", r["busy"]["stack"], "photo", r.get("photo"), "photo_ready", r.get("photo_ready"), "crop", r["development"].get("crop"), "heals", len(r["development"].get("heals", [])), "stack_blocker", r.get("stack_blocker"))
code, out = restack.call(exe, work, {"operation": "select_run", "stack_id": r.get("active_stack") or 0, "run_index": 0})
r3, _ = restack.wait_photo(exe, work, prev)
print("R3", json.dumps(restack.report(r3)))
print("R2", json.dumps(restack.report(prev)))
