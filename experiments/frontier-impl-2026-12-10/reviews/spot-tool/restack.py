"""Review of lane spot-tool, round 5: what a Start that carries a photograph's edits does to the render.

usage: python -I restack.py EXE SOURCE WORK

One headless desktop of EXE on scratch LOCALAPPDATA, catalog, output and capture settings imports SOURCE
(read only) and renders it twice under the GPU lock: first with no photograph open (the request carries
no edits), then with the first render's photograph open and one look edit made (an idle Start carries
the editor's recipe, as a queued Start now does too). Prints, for each run, the engine's colour-carry and
optical-restore lines, whether `region-recipe.json` was written, and the SHA-256 of `result.tiff`.
The instance is shut down through the helper and its process id is checked to be gone.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\review-spot\scripts\strehl-control.py")
LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")


def env_for(work):
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    env["XDG_CACHE_HOME"] = str(work / "state")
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
    return data["revision"], data["result"]


def call(exe, work, command):
    revision, _ = snapshot(exe, work)
    path = work / "request.json"
    path.write_text(json.dumps({"expected_revision": revision, "command": command}), encoding="utf-8")
    code, out, err = ctl(exe, work, "call", "--request", str(path))
    print(command.get("operation"), code, (out or err).strip()[:240], flush=True)
    return code, out


def wait_photo(exe, work, previous, limit=1800):
    start = time.monotonic()
    while time.monotonic() - start < limit:
        _, result = snapshot(exe, work)
        photo = (result.get("photo") or {}).get("source")
        busy = (result.get("busy") or {}).get("stack")
        if not busy and result.get("photo_ready") and photo and photo != previous:
            return photo, result
        time.sleep(5)
    raise SystemExit("render did not finish in time")


def report(photo):
    run = Path(photo).parent
    lines = [l for l in (run / "render.log").read_text(encoding="utf-8", errors="replace").splitlines()
             if l.startswith("colour carry") or l.startswith("optical restore")]
    digest = hashlib.sha256((run / "result.tiff").read_bytes()).hexdigest()[:16]
    return {"run": run.name, "region_recipe": (run / "region-recipe.json").exists(),
            "edits_file": (run / "result.strehl-edits.json").exists(), "result_sha256": digest,
            "engine": lines}


def main():
    exe, source, work = (Path(a).resolve() for a in sys.argv[1:4])
    work.mkdir(parents=True)
    (work / "state").mkdir()
    (work / "out").mkdir()
    settings = work / "capture.json"
    settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                    "lan": "127.0.0.0/8", "receiver_config": str(work / "receiver.json")}),
                        encoding="utf-8")
    code, out, err = ctl(exe, work, "launch", "--source", str(source), "--catalog", str(work / "catalog.json"),
                         "--output-dir", str(work / "out"), "--capture-settings", str(settings), timeout=120)
    print("launch", code, out.strip()[:200], err.strip()[:200], flush=True)
    assert code == 0
    pid = json.loads(out)["data"]["pid"]
    results = {}
    try:
        for _ in range(120):
            _, result = snapshot(exe, work)
            if result.get("source_count") and not result.get("stack_blocker"):
                break
            time.sleep(2)
        print("ready: sources", result.get("source_count"), "blocker", result.get("stack_blocker"), flush=True)
        while True:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                print("gpu lock held; waiting", flush=True)
                time.sleep(30)
        try:
            (LOCK / "owner.txt").write_text(f"review-spot {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
            call(exe, work, {"operation": "start_stack"})
            first, result = wait_photo(exe, work, None)
            results["no photograph open"] = report(first)
            print("first", json.dumps(results["no photograph open"]), flush=True)
            adjustments = dict(result["development"]["global"], contrast=20.0)
            call(exe, work, {"operation": "set_adjustments", "adjustments": adjustments})
            time.sleep(2)
            call(exe, work, {"operation": "start_stack"})
            second, _ = wait_photo(exe, work, first)
            results["photograph open, one edit"] = report(second)
            print("second", json.dumps(results["photograph open, one edit"]), flush=True)
        finally:
            (LOCK / "owner.txt").unlink(missing_ok=True)
            LOCK.rmdir()
    finally:
        code, out, err = ctl(exe, work, "shutdown", timeout=120)
        print("shutdown", code, out.strip()[:200], err.strip()[:200], flush=True)
        for _ in range(120):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(pid) not in alive:
                print("process", pid, "gone", flush=True)
                break
            time.sleep(1)
        else:
            print("process", pid, "STILL RUNNING", flush=True)
    (work / "restack.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
