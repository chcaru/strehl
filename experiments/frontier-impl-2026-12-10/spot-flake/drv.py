"""Lane spot-flake: helpers to drive a packaged desktop headless through scripts/strehl-control.py on
scratch state (LOCALAPPDATA, engine cache, catalog, output, capture settings). Adapted from the
review of lane spot-tool (reviews/spot-tool/restack.py)."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\spot-flake\scripts\strehl-control.py")
EXE = Path(r"C:\strehl-scratch\impl\integration\c13\package\Strehl.exe")
LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")
QUIET = Path(r"C:\strehl-scratch\impl\locks\quiet.flag")


def env_for(work):
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    env["XDG_CACHE_HOME"] = str(work / "state")
    return env


def ctl(work, *args, session="ready.json", timeout=60):
    command = [sys.executable, "-I", str(HELPER), "--exe", str(EXE), "--session-file", str(work / session),
               "--timeout", str(min(timeout, 300)), *args]
    done = subprocess.run(command, capture_output=True, text=True, env=env_for(work), timeout=timeout + 30)
    return done.returncode, done.stdout, done.stderr


def snapshot(work):
    code, out, err = ctl(work, "snapshot")
    assert code == 0, (code, err[-400:])
    data = json.loads(out)["data"]
    return data["revision"], data["result"]


def call(work, command, quiet=False):
    revision, _ = snapshot(work)
    path = work / "request.json"
    path.write_text(json.dumps({"expected_revision": revision, "command": command}), encoding="utf-8")
    code, out, err = ctl(work, "call", "--request", str(path))
    if not quiet:
        print("  call", command.get("operation"), "exit", code, (out or err).strip()[:200], flush=True)
    return code, out


def launch(work, *extra, session="ready.json"):
    code, out, err = ctl(work, "launch", "--catalog", str(work / "catalog.json"), "--output-dir",
                         str(work / "out"), "--capture-settings", str(work / "capture.json"), *extra,
                         session=session, timeout=120)
    print("  launch exit", code, out.strip()[:160], err.strip()[:200], flush=True)
    assert code == 0
    return json.loads(out)["data"]["pid"]


def alive(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
    return str(pid) in out


def wait_gone(pid, limit=120):
    for _ in range(limit):
        if not alive(pid):
            return True
        time.sleep(1)
    return False


def shutdown(work, pid):
    code, out, err = ctl(work, "shutdown", timeout=120)
    print("  shutdown exit", code, out.strip()[:120], err.strip()[:160], flush=True)
    gone = wait_gone(pid)
    print("  process", pid, "gone" if gone else "STILL RUNNING", flush=True)
    return code == 0 and gone


def kill(pid):
    """End a desktop this lane started (a crash), by its own process id."""
    done = subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, text=True)
    gone = wait_gone(pid, 30)
    print("  taskkill exit", done.returncode, "gone" if gone else "STILL RUNNING", flush=True)
    return gone


def wait_until(work, predicate, limit=900, every=2):
    start = time.monotonic()
    while time.monotonic() - start < limit:
        _, result = snapshot(work)
        if predicate(result):
            return result
        time.sleep(every)
    raise SystemExit("timed out")


def free_gb():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                         capture_output=True, text=True).stdout
    return int(out.strip()) / 1024 / 1024


def take_lock(owner):
    while True:
        while QUIET.exists():
            print("  quiet.flag present; waiting", flush=True)
            time.sleep(60)
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            print("  gpu lock held; waiting", flush=True)
            time.sleep(30)
    (LOCK / "owner.txt").write_text(f"{owner} {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")


def release_lock():
    (LOCK / "owner.txt").unlink(missing_ok=True)
    LOCK.rmdir()


def sha(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else None


def edits_summary(photo):
    """The look exposure and dot count saved beside `photo`, and the two files' hashes."""
    photo = Path(photo)
    edits = photo.with_suffix(".strehl-edits.json")
    dots = photo.with_suffix(".strehl-ground-spots.json")
    out = {"edits_sha": sha(edits), "dots_sha": sha(dots), "exposure": None, "dots": 0}
    if edits.exists():
        out["exposure"] = json.loads(edits.read_text(encoding="utf-8")).get("global", {}).get("exposure")
    if dots.exists():
        out["dots"] = len(json.loads(dots.read_text(encoding="utf-8")).get("ground_spots", []))
    return out
