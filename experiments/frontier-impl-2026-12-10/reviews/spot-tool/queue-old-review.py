"""Rule 56 for the queue (lane spot-tool, round 5): a packaged build opens a library whose queue holds a
queued Start with edits and dots, reads the queue, shuts down; the files are compared before and after.

usage: python -I queue-old.py EXE DEMO_COPY WORK
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\review-spot\scripts\strehl-control.py")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


def main():
    exe, demo, work = (Path(a).resolve() for a in sys.argv[1:4])
    work.mkdir(parents=True)
    (work / "state").mkdir()
    (work / "out").mkdir()
    env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    settings = work / "capture.json"
    settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                    "lan": "127.0.0.0/8", "receiver_config": str(work / "receiver.json")}),
                        encoding="utf-8")
    files = ["activities.json", "activities.ground-spots", "projects.json"]
    before = {f: sha(demo / f) for f in files}
    base = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file", str(work / "ready.json")]
    run = lambda *a: subprocess.run([*base, *a], capture_output=True, text=True, env=env, timeout=200)
    done = run("--timeout", "120", "launch", "--catalog", str(demo / "projects.json"), "--output-dir",
               str(work / "out"), "--capture-settings", str(settings))
    print("launch", done.returncode, done.stdout.strip()[:200], done.stderr.strip()[:300])
    pid = json.loads(done.stdout)["data"]["pid"]
    time.sleep(5)
    snap = json.loads(run("snapshot").stdout)["data"]["result"]
    acts = snap.get("activities", {})
    print("queue_paused", acts.get("queue_paused"), "waiting",
          [(w.get("title"), w.get("queued")) for w in acts.get("current", []) if w.get("queued") is not None])
    stack = [n["id"] for n in json.loads((demo / "projects.json").read_text(encoding="utf-8"))["nodes"]
             if n.get("kind") == "Stack"][0]
    request = work / "request.json"
    rev = json.loads(run("snapshot").stdout)["data"]["revision"]
    request.write_text(json.dumps({"expected_revision": rev, "command": {"operation": "move_queued_stack", "queue_id": 2, "position": 0}}),
                       encoding="utf-8")
    done = run("call", "--request", str(request))
    print("move_queued_stack", done.returncode, done.stdout.strip()[:200])
    time.sleep(3)
    done = run("shutdown")
    print("shutdown", done.returncode, done.stdout.strip()[:160])
    for _ in range(60):
        alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        if str(pid) not in alive:
            print("process", pid, "gone")
            break
        time.sleep(1)
    else:
        print("process", pid, "STILL RUNNING")
    after = {f: sha(demo / f) for f in files}
    for f in files:
        print(f, before[f], "->", after[f], "same" if before[f] == after[f] else "CHANGED")


if __name__ == "__main__":
    main()
