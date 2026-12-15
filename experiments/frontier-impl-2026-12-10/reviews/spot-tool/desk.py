"""Review of lane spot-tool: drive one headless Strehl desktop on a scratch copy of a saved run.

usage: python -I desk.py EXE WORK RUN_DIR PLAN.json

WORK is a fresh scratch folder: LOCALAPPDATA, the catalog (the owner's catalog record of the run, read
only, remapped onto RUN_DIR), a dead-end capture settings file and the outputs live there. PLAN.json is a
list of steps, each one of:
  ["click", u, v, reach_px]           clear_ground_spot
  ["grid", u0, v0, u1, v1, n, reach]  n x n clear_ground_spot clicks over the rectangle
  ["restore_all"], ["undo"], ["redo"]
  ["adjust", {"exposure": 0.3}]        set_adjustments on the whole photograph (other values kept)
  ["version", "name"]                  save_edit_version
  ["snapshot", "label"]                record the development recipe under the label
  ["copy", from, to]                   replace a file mid-session (another program)
  ["wait", seconds]
An optional fifth argument is a folder copied into the scratch LOCALAPPDATA before launch.
Every reply is written to WORK/replies.json. The instance is shut down through the helper and its process
id is checked to be gone; it is never killed.
"""
import json
import shutil
import os
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\review-spot\scripts\strehl-control.py")
OWNER_CATALOG = Path(r"C:\Users\chris\AppData\Local\Strehl\projects.json")
OWNER_RUN = r"C:\Users\chris\Pictures\Strehl\strehl-1795462016034-76572-0"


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


def call(exe, work, command):
    for _ in range(240):
        code, out, err = ctl(exe, work, "snapshot")
        assert code == 0, (code, err)
        snap = json.loads(out)
        path = work / "request.json"
        path.write_text(json.dumps({"expected_revision": snap["data"]["revision"], "command": command}),
                        encoding="utf-8")
        code, out, err = ctl(exe, work, "call", "--request", str(path))
        try:
            reply = json.loads(out) if out.strip() else {"error": err}
        except json.JSONDecodeError:
            reply = {"raw": out, "stderr": err}
        if "still loading" in json.dumps(reply):
            time.sleep(1.0)
            continue
        return code, reply
    return code, reply


def development(exe, work):
    code, out, err = ctl(exe, work, "snapshot")
    assert code == 0, (code, err)
    return json.loads(out)["data"]["result"].get("development")


def dots_file(path):
    """The dots file's count, None when absent, its first bytes when unreadable."""
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        return len(json.loads(text)["ground_spots"])
    except (ValueError, KeyError, TypeError):
        return "unreadable: " + text[:40]


def spot_count(exe, work):
    code, out, err = ctl(exe, work, "snapshot")
    assert code == 0, (code, err)
    result = json.loads(out)["data"]["result"]
    return result.get("ground_spots"), result.get("error")


def main():
    exe, work, run_dir, plan = (Path(a).resolve() for a in sys.argv[1:5])
    plan = json.loads(plan.read_text(encoding="utf-8"))
    work.mkdir(parents=True)
    (work / "state").mkdir()
    # Optional fifth argument: a folder whose contents seed LOCALAPPDATA before launch.
    if len(sys.argv) > 5:
        shutil.copytree(sys.argv[5], work / "state", dirs_exist_ok=True)
    (work / "out").mkdir()
    make_catalog(run_dir, work / "catalog.json")
    settings = work / "capture.json"
    settings.write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    code, out, err = ctl(exe, work, "launch", "--open-run", str(run_dir), "--catalog", str(work / "catalog.json"),
                         "--output-dir", str(work / "out"), "--capture-settings", str(settings), timeout=120)
    print("launch", code, out.strip()[:300], err.strip()[:300], flush=True)
    assert code == 0
    pid = json.loads(out)["data"]["pid"]
    replies = []
    try:
        for step in plan:
            kind = step[0]
            if kind == "click":
                cmds = [{"operation": "clear_ground_spot", "at": [step[1], step[2]], "reach_px": step[3]}]
            elif kind == "grid":
                u0, v0, u1, v1, n, reach = step[1:]
                cmds = [{"operation": "clear_ground_spot",
                         "at": [u0 + (u1 - u0) * (i + 0.5) / n, v0 + (v1 - v0) * (j + 0.5) / n],
                         "reach_px": reach} for j in range(n) for i in range(n)]
            elif kind == "restore_all":
                cmds = [{"operation": "restore_ground_spots"}]
            elif kind in ("undo", "redo"):
                cmds = [{"operation": kind}]
            elif kind == "adjust":
                current = development(exe, work)
                adjustments = dict(current["global"], **step[1])
                cmds = [{"operation": "set_adjustments", "adjustments": adjustments}]
            elif kind == "version":
                cmds = [{"operation": "save_edit_version", "name": step[1]}]
            elif kind == "snapshot":
                dots = run_dir / "result.strehl-ground-spots.json"
                replies.append({"step": step, "development": development(exe, work),
                                "ground_spots": spot_count(exe, work)[0],
                                "error": spot_count(exe, work)[1],
                                "dots_file": dots_file(dots)})
                print(step, flush=True)
                continue
            elif kind == "copy":
                # ["copy", from, to]: another program changes a file mid-session.
                shutil.copyfile(step[1], step[2])
                replies.append({"step": step})
                print(step, flush=True)
                continue
            elif kind == "wait":
                time.sleep(step[1])
                continue
            else:
                raise SystemExit(f"unknown step {step}")
            for command in cmds:
                code, reply = call(exe, work, command)
                replies.append({"step": step, "command": command, "exit": code, "reply": reply})
                text = json.dumps(reply.get("data", reply))
                print(kind, command.get("at", ""), code, text[:220], flush=True)
        (work / "replies.json").write_text(json.dumps(replies, indent=2), encoding="utf-8")
        time.sleep(3.0)
    finally:
        code, out, err = ctl(exe, work, "shutdown", timeout=60)
        print("shutdown", code, out.strip()[:300], err.strip()[:300], flush=True)
        for _ in range(60):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(pid) not in alive:
                print("process", pid, "gone", flush=True)
                break
            time.sleep(1.0)
        else:
            print("process", pid, "STILL RUNNING", flush=True)


if __name__ == "__main__":
    main()
