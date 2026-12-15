"""Lane spot-flake, real path on candidate 13: a queued stack across a restart.

usage: python -I trial.py WORK MODE LOAD TAG
  MODE  product: the queued item as the product makes it (Queue a render while another stack renders);
        attach:  the same, then, with no desktop running, the item is given B's photograph and an older
                 frozen recipe (exposure 0.0, no dots) by this worktree's build (`probe_attach_photo`),
                 as a queued Start made with the photograph open would carry it.
  LOAD  0 or N busy processes (started and stopped here by their own ids) from the restart to the run's end.

Steps: launch; render A; while it renders, queue B; end the desktop by its own process id (a crash);
[attach]; launch again on the same state; resume the queue; wait for B's run; record what the run carried
and whether B's photograph's saved edits and dots files changed. Appends one JSON line to WORK/trials.jsonl.
"""
import glob
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drv  # noqa: E402

work, mode, load, tag = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
setup = json.loads((work / "setup.json").read_text(encoding="utf-8"))
b_photo = Path(setup["b_photo"].replace("\\\\?\\", "").replace("\\?\\", "")).with_name("result.tiff")
stacks = setup["stacks"]
rec = {"tag": tag, "mode": mode, "load": load, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
rec["b_before"] = drv.edits_summary(b_photo)
real_ctl = drv.ctl


def use(session):
    drv.ctl = lambda w, *a, session=session, timeout=60: real_ctl(w, *a, session=session, timeout=timeout)


def queue_view(result):
    acts = result.get("activities") or {}
    return {"paused": acts.get("queue_paused"),
            "items": [(c.get("title"), c.get("queued"), c.get("state")) for c in acts.get("current", [])]}


burners = []
pid2 = None
drv.take_lock(f"spot-flake trial {tag}")
try:
    free = drv.free_gb()
    rec["free_gb_before"] = round(free, 1)
    assert free >= 30, f"only {free:.1f} GB free"
    s1 = f"ready-{tag}-1.json"
    use(s1)
    pid1 = drv.launch(work, "--grant", r"C:\strehl-scratch\impl\spot-flake\src", session=s1)
    first = drv.wait_until(work, lambda r: bool(r.get("projects")), limit=120)
    # A queue left by an earlier aborted trial is cleared first.
    for c in (first.get("activities") or {}).get("current", []):
        if c.get("queued") is not None:
            drv.call(work, {"operation": "remove_queued_stack", "queue_id": c["queued"]})
            rec.setdefault("leftover_removed", []).append(c.get("queued"))
    drv.call(work, {"operation": "select_stack", "id": stacks["a"]})
    drv.wait_until(work, lambda r: r["active_stack"] == stacks["a"] and r.get("source_count")
                   and not r.get("stack_blocker"), limit=180)
    drv.call(work, {"operation": "start_stack"})
    during = drv.wait_until(work, lambda r: (r.get("busy") or {}).get("stack"), limit=60, every=1)
    rec["during_a"] = {"photo": (during.get("photo") or {}).get("source")}
    code, reply = drv.call(work, {"operation": "queue_stack", "id": stacks["b"]})
    rec["queue_stack_exit"] = code
    deadline = time.monotonic() + 15
    stored = None
    while time.monotonic() < deadline:
        try:
            stored = json.loads((work / "activities.json").read_text(encoding="utf-8"))
            if stored.get("queue"):
                break
        except Exception:
            pass
        time.sleep(0.5)
    rec["stored_queue"] = [{"id": q.get("id"), "stack": q.get("stack"), "photo": q.get("photo")}
                           for q in (stored or {}).get("queue", [])]
    rec["extras_file_before_restart"] = (work / "activities.ground-spots").exists()
    _, r = drv.snapshot(work)
    rec["queue_before_crash"] = queue_view(r)
    rec["crash_gone"] = drv.kill(pid1)
    assert rec["crash_gone"]
    # The crashed desktop's catalog lease: removed only when it names that (verified gone) process.
    lease = work / "catalog.json.headless-lock"
    if lease.exists() and lease.read_text(encoding="utf-8").strip() == str(pid1) and not drv.alive(pid1):
        lease.unlink()
        rec["stale_lease_removed"] = True
    if mode == "attach":
        stale = json.loads(b_photo.with_suffix(".strehl-edits.json").read_text(encoding="utf-8"))
        stale["global"]["exposure"] = 0.0
        stale_path = work / f"stale-{tag}.json"
        stale_path.write_text(json.dumps(stale), encoding="utf-8")
        binary = max(glob.glob(r"C:\strehl-scratch\impl\wt\spot-flake\target\debug\deps\strehl_ui-*.exe"),
                     key=os.path.getmtime)
        env = dict(os.environ, PROBE_ACT=str(work / "activities.json"), PROBE_PHOTO=str(b_photo),
                   PROBE_RECIPE=str(stale_path))
        done = subprocess.run([binary, "activity_queue::tests::probe_attach_photo", "--exact", "--ignored",
                               "--nocapture"], capture_output=True, text=True, env=env, timeout=120)
        line = [l for l in done.stdout.splitlines() if "PROBE attached" in l]
        rec["attach"] = {"exit": done.returncode, "line": line[0] if line else done.stdout[-400:]}
        assert done.returncode == 0, done.stdout + done.stderr
    for _ in range(load):
        burners.append(subprocess.Popen([sys.executable, "-I", "-c", "while True: pass"]))
    s2 = f"ready-{tag}-2.json"
    use(s2)
    pid2 = drv.launch(work, "--grant", r"C:\strehl-scratch\impl\spot-flake\src", session=s2)
    restarted = drv.wait_until(work, lambda r: bool(r.get("projects")), limit=120)
    rec["after_restart"] = {"photo": (restarted.get("photo") or {}).get("source"), **queue_view(restarted)}
    drv.call(work, {"operation": "resume_queue"})
    t0 = time.monotonic()
    done_r = drv.wait_until(work, lambda r: not (r.get("busy") or {}).get("stack") and r.get("photo_ready")
                            and (r.get("photo") or {}).get("source")
                            and not (r.get("activities") or {}).get("current"), limit=900, every=3)
    rec["wait_s"] = round(time.monotonic() - t0, 1)
    photo = Path(done_r["photo"]["source"].replace("\\\\?\\", "").replace("\\?\\", ""))
    run = photo.parent
    log = (run / "render.log").read_text(encoding="utf-8", errors="replace")
    rec["run"] = {"dir": run.name, "source_b": ("src\\\\b" in log) or ("src\\b\"" in log) or ("src\\b " in log),
                  "region_recipe_argument": "--region-recipe" in log,
                  "carried": drv.edits_summary(run / "result.tiff"),
                  "open_exposure": done_r["development"]["global"]["exposure"],
                  "open_ground_spots": done_r.get("ground_spots")}
    hist = (done_r.get("activities") or {}).get("history") or []
    rec["history_newest"] = [(h.get("title"), h.get("outcome"), h.get("summary")) for h in hist[:2]]
finally:
    for p in burners:
        p.kill()
        p.wait()
    rec["burners_stopped"] = len(burners)
    if pid2 is not None:
        rec["shutdown_ok"] = drv.shutdown(work, pid2)
    drv.release_lock()
rec["b_after"] = drv.edits_summary(b_photo)
rec["b_files_unchanged"] = rec["b_after"] == rec["b_before"]
with open(work / "trials.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec, indent=1))
