"""Export one photograph (no dots) from a packaged desktop build, every format, for a byte comparison between
builds (integration, candidate 10). Modeled on lane spot-tool's desk.py.

usage: python -I exp.py EXE WORK

WORK is a fresh scratch folder. The owner's run strehl-1796517716087-30520-0 is copied into WORK/run (read
only at the source); the catalog holds the owner's record of it remapped onto the copy; LOCALAPPDATA, a
dead-end capture settings file and the outputs live in WORK. The instance is launched headless, asked for
the exports through the control helper, then shut down and its process checked gone. Writes WORK/exports.json
(file name -> sha256).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py")
OWNER_CATALOG = Path(r"C:\Users\chris\AppData\Local\Strehl\projects.json")
OWNER_RUN = r"C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0"
FORMATS = [("jpeg", {}), ("png", {}), ("tiff", {}), ("avif", {"hdr": True}), ("avif", {"hdr": False})]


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


def snapshot(exe, work):
    code, out, err = ctl(exe, work, "snapshot")
    assert code == 0, (code, err)
    data = json.loads(out)["data"]
    result = data["result"]
    result["revision"] = data["revision"]
    return result


def call(exe, work, command):
    path = work / "request.json"
    path.write_text(json.dumps({"expected_revision": snapshot(exe, work)["revision"], "command": command}),
                    encoding="utf-8")
    code, out, err = ctl(exe, work, "call", "--request", str(path))
    try:
        reply = json.loads(out) if out.strip() else {"error": err}
    except json.JSONDecodeError:
        reply = {"raw": out, "stderr": err}
    return code, reply


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    exe, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    work.mkdir(parents=True)
    (work / "state").mkdir()
    (work / "out").mkdir()
    run = work / "run"
    shutil.copytree(OWNER_RUN, run)
    make_catalog(run, work / "catalog.json")
    before = {p.name for p in run.iterdir()}
    settings = work / "capture.json"
    settings.write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    code, out, err = ctl(exe, work, "launch", "--open-run", str(run), "--catalog", str(work / "catalog.json"),
                         "--output-dir", str(work / "out"), "--capture-settings", str(settings), timeout=120)
    print("launch", code, out.strip()[:300], err.strip()[:300], flush=True)
    assert code == 0
    pid = json.loads(out)["data"]["pid"]
    log = []
    try:
        deadline = time.monotonic() + 300
        while True:
            s = snapshot(exe, work)
            if not s["busy"]["photo"] and not s["busy"]["opening"]:
                break
            assert time.monotonic() < deadline, "photo never loaded"
            time.sleep(1.0)
        print("photo", json.dumps(s.get("photo")), "ready", s.get("photo_ready"), "ground_spots",
              s.get("ground_spots"), flush=True)
        for fmt, extra in FORMATS:
            name = f"x-{fmt}" + ("-hdr" if extra.get("hdr") else "-sdr" if fmt == "avif" else "")
            deadline = time.monotonic() + 300
            while True:
                code, reply = call(exe, work, {"operation": "export", "file_name": name, "format": fmt, **extra})
                text = json.dumps(reply)
                if code != 0 and ("loading" in text or "Open a completed photograph" in text) \
                        and time.monotonic() < deadline:
                    time.sleep(2.0)
                    continue
                break
            print(name, code, json.dumps(reply)[:300], flush=True)
            log.append({"name": name, "exit": code, "reply": reply})
            deadline = time.monotonic() + 600
            time.sleep(1.0)
            while True:
                s = snapshot(exe, work)
                if not s["busy"]["export"]:
                    break
                assert time.monotonic() < deadline, "export never finished"
                time.sleep(1.0)
            print("  export state", json.dumps(s.get("export"))[:300], "error", s.get("error"), flush=True)
            log.append({"name": name, "after": s.get("export"), "error": s.get("error")})
    finally:
        code, out, err = ctl(exe, work, "shutdown", timeout=60)
        print("shutdown", code, out.strip()[:200], err.strip()[:200], flush=True)
        for _ in range(60):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(pid) not in alive:
                print("process", pid, "gone", flush=True)
                break
            time.sleep(1.0)
        else:
            print("process", pid, "STILL RUNNING", flush=True)
    new = sorted(p for p in run.iterdir() if p.name not in before)
    hashes = {p.name: sha(p) for p in new if p.is_file()}
    for k, v in hashes.items():
        print(k, v, flush=True)
    (work / "exports.json").write_text(json.dumps({"hashes": hashes, "log": log}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
