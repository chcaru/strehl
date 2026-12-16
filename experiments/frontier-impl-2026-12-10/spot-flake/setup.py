"""Lane spot-flake, real path, set-up: a scratch library on candidate 13 with stacks A and B (copies of a
kept night-5 stack); B rendered once; its photograph given a look edit (exposure 0.75) and dots cleared
through the control interface. Writes WORK/setup.json."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drv  # noqa: E402

work = Path(sys.argv[1])
work.mkdir(parents=True)
(work / "state").mkdir()
(work / "out").mkdir()
(work / "capture.json").write_text(json.dumps({
    "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
    "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
src = Path(r"C:\strehl-scratch\impl\spot-flake\src")
out = {}
pid = drv.launch(work, "--source", str(src / "a"), "--grant", str(src), session="ready-setup.json")
drv_ctl = drv.ctl
drv.ctl = lambda w, *a, session="ready-setup.json", timeout=60: drv_ctl(w, *a, session=session, timeout=timeout)
try:
    result = drv.wait_until(work, lambda r: r.get("source_count") and not r.get("stack_blocker"), limit=120)
    grant = result["grants"]["id"] if isinstance(result["grants"], dict) else result["grants"][0]["id"]
    drv.call(work, {"operation": "import_stack", "grant_id": grant, "relative_path": "b", "name": "b"})
    result = drv.wait_until(work, lambda r: any(p["kind"] == "Stack" and p["name"] == "b" for p in r["projects"])
                            and r.get("source_count") and not r.get("stack_blocker"), limit=120)
    stacks = {p["name"]: p["id"] for p in result["projects"] if p["kind"] == "Stack"}
    out["stacks"] = stacks
    print("stacks", stacks, "active", result["active_stack"], flush=True)
    if result["active_stack"] != stacks["b"]:
        drv.call(work, {"operation": "select_stack", "id": stacks["b"]})
        drv.wait_until(work, lambda r: r["active_stack"] == stacks["b"] and r.get("source_count")
                       and not r.get("stack_blocker"), limit=120)
    print("free memory GB", round(drv.free_gb(), 1), flush=True)
    drv.take_lock("spot-flake setup")
    try:
        drv.call(work, {"operation": "start_stack"})
        result = drv.wait_until(work, lambda r: not (r.get("busy") or {}).get("stack") and r.get("photo_ready")
                                and (r.get("photo") or {}).get("source"), limit=900, every=3)
    finally:
        drv.release_lock()
    photo = result["photo"]["source"]
    out["b_photo"] = photo
    print("B photo", photo, flush=True)
    recipe = dict(result["development"])
    recipe["global"] = dict(recipe["global"], exposure=0.75)
    drv.call(work, {"operation": "set_develop", "recipe": recipe})
    cleared = []
    count = 0
    tries = 0
    for reach in (50, 120):
        for j in range(10):
            for i in range(10):
                if len(cleared) >= 2:
                    break
                at = [(i + 0.5) / 10, (j + 0.5) / 10]
                code, reply = drv.call(work, {"operation": "clear_ground_spot", "at": at, "reach_px": reach},
                                       quiet=True)
                tries += 1
                try:
                    data = json.loads(reply)["data"]["result"]
                except Exception:
                    data = {"raw": (reply or "")[:200], "exit": code}
                if tries <= 3:
                    print("  reply", at, reach, json.dumps(data)[:200], flush=True)
                n = data.get("ground_spots") if isinstance(data, dict) else None
                if isinstance(n, int) and n > count:
                    count = n
                    cleared.append({"at": at, "reach": reach, "reply": data})
                    print("  dot", at, reach, json.dumps(data)[:200], flush=True)
        if cleared:
            break
    print("  clicks tried", tries, "dots", count, flush=True)
    out["dots_cleared"] = cleared
    time.sleep(4)
    _, result = drv.snapshot(work)
    out["snapshot_ground_spots"] = result.get("ground_spots")
    out["snapshot_exposure"] = result["development"]["global"]["exposure"]
finally:
    drv.shutdown(work, pid)
out["b_photo_saved"] = drv.edits_summary(out["b_photo"]) if "b_photo" in out else None
(work / "setup.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1)[:3000])
