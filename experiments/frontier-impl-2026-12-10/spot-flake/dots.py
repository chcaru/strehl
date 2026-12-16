"""Lane spot-flake, real path, set-up part 2: open B's photograph on candidate 13, put the ground key on by
hand (the photograph's ground was not dark enough for the key to be seeded on opening), and clear dust dots
with the Heal tool's Clear to ground (`clear_ground_spot`). Appends to WORK/setup.json."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drv  # noqa: E402

work = Path(sys.argv[1])
pedestal = float(sys.argv[2])
threshold = float(sys.argv[3])
setup = json.loads((work / "setup.json").read_text(encoding="utf-8"))
session = f"ready-dots-{int(time.time())}.json"
drv_ctl = drv.ctl
drv.ctl = lambda w, *a, session=session, timeout=60: drv_ctl(w, *a, session=session, timeout=timeout)
pid = drv.launch(work, "--grant", r"C:\strehl-scratch\impl\spot-flake\src", session=session)
cleared = []
try:
    result = drv.wait_until(work, lambda r: bool(r.get("projects")), limit=120)
    b = setup["stacks"]["b"]
    print("photo at launch", (result.get("photo") or {}).get("source"), "active", result["active_stack"])
    if (result.get("photo") or {}).get("source") != setup["b_photo"]:
        drv.call(work, {"operation": "select_run", "stack_id": b, "run_index": 0})
    result = drv.wait_until(work, lambda r: (r.get("photo") or {}).get("source") == setup["b_photo"]
                            and r.get("photo_ready"), limit=180)
    recipe = dict(result["development"])
    print("development at open: exposure", recipe["global"]["exposure"], "backdrop", recipe.get("backdrop"))
    recipe["backdrop"] = {"threshold": threshold, "softness": 0.0, "key": "ground", "pedestal": pedestal}
    drv.call(work, {"operation": "set_develop", "recipe": recipe})
    count = 0
    findings = {}
    for reach in (40, 100):
        for j in range(12):
            for i in range(12):
                if count >= 2:
                    break
                at = [(i + 0.5) / 12, (j + 0.5) / 12]
                code, reply = drv.call(work, {"operation": "clear_ground_spot", "at": at, "reach_px": reach},
                                       quiet=True)
                try:
                    data = json.loads(reply)["data"]["result"]
                except Exception:
                    data = {"raw": (reply or "")[:160], "exit": code}
                said = str(data.get("result"))[:40]
                findings[said] = findings.get(said, 0) + 1
                n = data.get("ground_spots")
                if isinstance(n, int) and n > count:
                    count = n
                    cleared.append({"at": at, "reach": reach, "reply": data})
                    print("  dot", at, reach, json.dumps(data)[:200], flush=True)
        if count >= 2:
            break
    print("  findings", findings, flush=True)
    time.sleep(4)
    _, result = drv.snapshot(work)
    print("snapshot: exposure", result["development"]["global"]["exposure"], "ground_spots",
          result.get("ground_spots"))
finally:
    drv.shutdown(work, pid)
setup["dots"] = {"pedestal": pedestal, "threshold": threshold, "cleared": cleared}
setup["b_photo_saved"] = drv.edits_summary(Path(setup["b_photo"]).with_name("result.tiff"))
(work / "setup.json").write_text(json.dumps(setup, indent=1), encoding="utf-8")
print(json.dumps(setup["b_photo_saved"]))
