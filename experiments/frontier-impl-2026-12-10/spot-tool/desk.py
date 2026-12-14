"""Drive one headless Strehl desktop of a given build on a scratch copy of a saved run (lane spot-tool).

usage: python -I desk.py EXE WORK RUN_DIR [clicks.json]

WORK is a fresh scratch folder: LOCALAPPDATA, the catalog (one record, the owner's record of the 30520 run
remapped onto RUN_DIR), a dead-end capture settings file and the outputs all live there. clicks.json is a
list of [u, v] (normalized photograph coordinates); each becomes one clear_ground_spot request with a fresh
expected_revision. The replies are written to WORK/clicks-out.json. The instance is shut down through the
helper and its process id is checked to be gone.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\spot-tool\scripts\strehl-control.py")
OWNER_CATALOG = Path(r"C:\Users\chris\AppData\Local\Strehl\projects.json")
OWNER_RUN = r"C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0"


def plain(value):
    return value[4:] if isinstance(value, str) and value.startswith("\\\\?\\") else value


def make_catalog(run_dir, path):
    data = json.loads(OWNER_CATALOG.read_text(encoding="utf-8"))
    record = [r for r in data["runs"] if plain(r["directory"]).lower() == OWNER_RUN.lower()]
    assert len(record) == 1
    record = json.loads(json.dumps(record[0]))
    for key in ("directory", "output", "log"):
        record[key] = plain(record[key]).replace(OWNER_RUN, str(run_dir))
    catalog = {"layout": data.get("layout", {}), "runs": [record], "nodes": [], "selected": None,
               "next_node_id": 1}
    path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")


def env_for(work):
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    return env


def ctl(exe, work, *args, timeout=60):
    command = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file",
               str(work / "ready.json"), "--timeout", str(min(timeout, 300)), *args]
    done = subprocess.run(command, capture_output=True, text=True, env=env_for(work), timeout=timeout + 30)
    return done.returncode, done.stdout, done.stderr


def call(exe, work, request):
    path = work / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    code, out, err = ctl(exe, work, "call", "--request", str(path))
    try:
        reply = json.loads(out) if out.strip() else {"error": err}
    except json.JSONDecodeError:
        reply = {"raw": out, "stderr": err}
    return code, reply


def revision(exe, work):
    code, out, err = ctl(exe, work, "snapshot")
    assert code == 0, (code, err)
    return json.loads(out)["data"]["revision"]


def main():
    exe, work, run_dir = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    clicks = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else []
    work.mkdir(parents=True)
    (work / "state").mkdir()
    (work / "out").mkdir()
    make_catalog(run_dir, work / "catalog.json")
    settings = work / "capture.json"
    settings.write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    code, out, err = ctl(exe, work, "launch", "--open-run", str(run_dir), "--catalog", str(work / "catalog.json"),
                         "--output-dir", str(work / "out"), "--capture-settings", str(settings), timeout=120)
    print("launch", code, out.strip(), err.strip())
    assert code == 0
    pid = json.loads(out)["data"]["pid"]
    replies = []
    try:
        for uv in clicks:
            deadline = time.monotonic() + 180
            while True:
                code, reply = call(exe, work, {"expected_revision": revision(exe, work),
                                               "command": {"operation": "clear_ground_spot", "at": uv,
                                                           "reach_px": 8}})
                text = json.dumps(reply)
                if "still loading" in text and time.monotonic() < deadline:
                    time.sleep(1.0)
                    continue
                break
            replies.append({"at": uv, "exit": code, "reply": reply})
            print(uv, code, json.dumps(reply)[:300])
        (work / "clicks-out.json").write_text(json.dumps(replies, indent=2), encoding="utf-8")
        # Let the editor save the photograph's edits before the shutdown.
        time.sleep(3.0)
    finally:
        code, out, err = ctl(exe, work, "shutdown", timeout=60)
        print("shutdown", code, out.strip()[:300], err.strip()[:300])
        for _ in range(60):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(pid) not in alive:
                print("process", pid, "gone")
                break
            time.sleep(1.0)
        else:
            print("process", pid, "STILL RUNNING")


if __name__ == "__main__":
    main()
