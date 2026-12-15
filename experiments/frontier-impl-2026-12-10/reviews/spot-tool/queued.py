"""Review of lane spot-tool, round 6: a real Start pressed while a stack renders, in a headless desktop of
a build with the review-only hook (`review-hook.py`), on scratch LOCALAPPDATA (engine cache too), catalog,
output and capture settings. SOURCE is read only.

usage: python -I queued.py HOOKED_EXE SOURCE WORK

1. Start with nothing open (R1). 2. Edit R1 (look, crop, heal, up to three dots). 3. Start (R2, idle,
the photograph open). 4. While R2 renders: what the workspace holds, then Start again (queued, R3). 5. R3
runs after R2. 6. Start (R4); while it renders, Start again (queued); the instance is then ended by
process tree (a crash), started again on the same state, the queue resumed (R5).
Every run's engine lines, edits file and result hash go to WORK/queued.json.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import restack  # noqa: E402

LOCK = restack.LOCK


def wait_until(exe, work, predicate, limit=1800, every=3):
    start = time.monotonic()
    while time.monotonic() - start < limit:
        _, result = restack.snapshot(exe, work)
        if predicate(result):
            return result
        time.sleep(every)
    raise SystemExit("timed out")


def photo_of(result):
    return (result.get("photo") or {}).get("source")


def busy(result):
    return bool((result.get("busy") or {}).get("stack"))


def queue_of(result):
    acts = result.get("activities") or {}
    return [(w.get("title"), w.get("queued")) for w in acts.get("current", []) if w.get("queued") is not None], \
        acts.get("queue_paused")


def launch(exe, work, source, session):
    code, out, err = restack.ctl(exe, work, "--session-file", str(work / session), "launch", "--source",
                                 str(source), "--catalog", str(work / "catalog.json"), "--output-dir",
                                 str(work / "out"), "--capture-settings", str(work / "capture.json"),
                                 timeout=120)
    print("launch", code, out.strip()[:160], err.strip()[:200], flush=True)
    assert code == 0
    return json.loads(out)["data"]["pid"]


def main():
    exe, source, work = (Path(a).resolve() for a in sys.argv[1:4])
    restack.SENDING = None
    work.mkdir(parents=True)
    (work / "state").mkdir()
    (work / "out").mkdir()
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    import os
    os.environ["STREHL_REVIEW_QUEUE_START"] = "1"
    real_env = restack.env_for
    restack.env_for = lambda w: dict(real_env(w), STREHL_REVIEW_QUEUE_START="1")
    pid = launch(exe, work, source, "ready.json")
    out = {"runs": {}, "during": {}}
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            print("gpu lock held; waiting", flush=True)
            time.sleep(30)
    pid2 = None
    try:
        (LOCK / "owner.txt").write_text(f"review-spot {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
        wait_until(exe, work, lambda r: r.get("source_count") and not r.get("stack_blocker"))
        restack.call(exe, work, {"operation": "start_stack"})
        r1, result = restack.wait_photo(exe, work, None)
        out["runs"]["R1 first stack"] = restack.report(r1)
        recipe = dict(result["development"])
        recipe["global"] = dict(recipe["global"], contrast=20.0, vibrance=50.0)
        recipe["crop"] = {"min": [0.1, 0.1], "max": [0.9, 0.85]}
        recipe["heals"] = [{"center": [0.31, 0.27], "radius": [0.004, 0.006], "source_offset": [0.01, 0.0]}]
        restack.call(exe, work, {"operation": "set_develop", "recipe": recipe})
        cleared = 0
        for j in range(8):
            for i in range(8):
                if cleared < 3:
                    _, reply = restack.call(exe, work, {"operation": "clear_ground_spot",
                                                         "at": [(i + 0.5) / 8, (j + 0.5) / 8], "reach_px": 50})
                    cleared += "cleared" in reply
        time.sleep(3)
        restack.call(exe, work, {"operation": "start_stack"})
        during = wait_until(exe, work, busy, limit=60, every=1)
        out["during"]["R2 rendering"] = {"photo": photo_of(during), "ground_spots": during.get("ground_spots"),
                                         "crop": during["development"].get("crop"),
                                         "heals": len(during["development"].get("heals", []))}
        code, reply = restack.call(exe, work, {"operation": "start_stack"})
        out["during"]["Start while R2 renders"] = json.loads(reply).get("data") if reply.strip() else reply
        _, after = restack.snapshot(exe, work)
        out["during"]["queue"] = queue_of(after)
        r2, _ = restack.wait_photo(exe, work, r1)
        out["runs"]["R2 idle Start, photograph edited"] = restack.report(r2)
        r3, _ = restack.wait_photo(exe, work, r2)
        out["runs"]["R3 the queued Start"] = restack.report(r3)
        # The restart: Start, Start again while it renders, then the instance ends.
        restack.call(exe, work, {"operation": "start_stack"})
        wait_until(exe, work, busy, limit=60, every=1)
        code, reply = restack.call(exe, work, {"operation": "start_stack"})
        _, after = restack.snapshot(exe, work)
        out["during"]["queued before the crash"] = queue_of(after)
        time.sleep(4)
        killed = subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, text=True)
        out["during"]["taskkill"] = killed.stdout.strip()[-300:]
        time.sleep(5)
        acts = work / "state" / "Strehl"
        out["during"]["state after the crash"] = sorted(p.name for p in acts.iterdir()) if acts.exists() else []
        gone = str(pid) not in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                                              capture_output=True, text=True).stdout
        out["during"]["crashed process gone"] = gone
        # The dead instance's catalog lease is stale; the process is verified gone first.
        if gone:
            for stale in work.glob("catalog*.lock"):
                stale.unlink()
        pid2 = launch(exe, work, source, "ready2.json")
        restack_session = work / "ready.json"
        (work / "ready.json").unlink(missing_ok=True)
        (work / "ready2.json").rename(restack_session)
        restarted = wait_until(exe, work, lambda r: r.get("source_count") is not None, limit=120)
        out["during"]["queue after the restart"] = queue_of(restarted)
        restack.call(exe, work, {"operation": "resume_queue"})
        r5, _ = restack.wait_photo(exe, work, photo_of(restarted))
        out["runs"]["R5 the queued Start after a restart"] = restack.report(r5)
    finally:
        (LOCK / "owner.txt").unlink(missing_ok=True)
        LOCK.rmdir()
        code, text, err = restack.ctl(exe, work, "shutdown", timeout=120)
        print("shutdown", code, text.strip()[:160], err.strip()[:160], flush=True)
        for p in (pid, pid2):
            if p is None:
                continue
            for _ in range(120):
                alive = subprocess.run(["tasklist", "/FI", f"PID eq {p}", "/NH"], capture_output=True,
                                       text=True).stdout
                if str(p) not in alive:
                    print("process", p, "gone", flush=True)
                    break
                time.sleep(1)
            else:
                print("process", p, "STILL RUNNING", flush=True)
    (work / "queued.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=1)[:6000])


if __name__ == "__main__":
    main()
