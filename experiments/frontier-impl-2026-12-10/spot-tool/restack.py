"""Real re-stacks through a headless desktop of this branch (lane spot-tool, round 6).

usage: python -I restack.py EXE CAPTURE WORK [always]

One session, scratch LOCALAPPDATA (so the engine cache too), catalog, output and capture settings; the
capture is read only (its listing is hashed before and after). Start with no photograph open; then, with the
first run's photograph open, a look and a crop are set and Start is pressed again. With `always` the
desktop runs with STREHL_REGION_RECIPE=always (the old sending). Each run: whether region-recipe.json was
written and sent, the engine's colour-carry and optical-restore lines, and result.tiff's SHA-256.
Holds the GPU lock while it renders.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\spot-tool\scripts\strehl-control.py")
LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def listing(capture):
    h = hashlib.sha256()
    for p in sorted(capture.rglob("*")):
        st = p.stat()
        h.update(f"{p.relative_to(capture)}|{st.st_size}|{st.st_mtime_ns}\n".encode())
    return h.hexdigest()[:16]


def main():
    exe, capture, work = (Path(a).resolve() for a in sys.argv[1:4])
    always = len(sys.argv) > 4 and sys.argv[4] == "always"
    work.mkdir(parents=True)
    for d in ("state", "out"):
        (work / d).mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    if always:
        env["STREHL_REGION_RECIPE"] = "always"
    settings = work / "capture.json"
    settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                    "lan": "127.0.0.0/8", "receiver_config": str(work / "receiver.json")}),
                        encoding="utf-8")
    base = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file", str(work / "ready.json")]

    def run(*a, timeout=60):
        return subprocess.run([*base, "--timeout", str(timeout), *a], capture_output=True, text=True, env=env,
                              timeout=timeout + 60)

    def snap():
        out = run("snapshot")
        data = json.loads(out.stdout)["data"]
        return data["revision"], data["result"]

    def call(command):
        rev, _ = snap()
        path = work / "request.json"
        path.write_text(json.dumps({"expected_revision": rev, "command": command}), encoding="utf-8")
        done = run("call", "--request", str(path))
        return done.returncode, done.stdout.strip()[:300]

    before = listing(capture)
    report = {"always": always, "capture_listing_before": before, "runs": []}
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            print("gpu lock held; waiting", flush=True)
            time.sleep(30)
    pid = None
    try:
        (LOCK / "owner.txt").write_text(f"spot-tool {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
        done = run("launch", "--source", str(capture), "--catalog", str(work / "catalog.json"), "--output-dir",
                   str(work / "out"), "--capture-settings", str(settings), timeout=120)
        print("launch", done.returncode, done.stdout.strip()[:160], done.stderr.strip()[:300], flush=True)
        pid = json.loads(done.stdout)["data"]["pid"]
        deadline = time.monotonic() + 300
        while True:
            _, s = snap()
            if s.get("source_count") and not s.get("stack_blocker"):
                break
            assert time.monotonic() < deadline, s.get("stack_blocker")
            time.sleep(2)
        print("ready: sources", s.get("source_count"), flush=True)

        def stack(label):
            seen = {p.parent for p in (work / "out").rglob("result.tiff")}
            print("start_stack", *call({"operation": "start_stack"}), flush=True)
            deadline = time.monotonic() + 1800
            while True:
                time.sleep(5)
                _, s = snap()
                runs = {p.parent for p in (work / "out").rglob("result.tiff")} - seen
                if runs and s.get("photo_ready") and not s.get("stack_blocker"):
                    break
                assert time.monotonic() < deadline, "render never finished"
            directory = runs.pop()
            log = (directory / "render.log").read_text(encoding="utf-8", errors="replace")
            arguments = next((line for line in log.splitlines() if line.startswith("Arguments:")), "")
            lines = [line.strip() for line in log.splitlines()
                     if line.startswith(("colour carry", "optical restore"))]
            entry = {"label": label, "run": directory.name,
                     "region_recipe_file": (directory / "region-recipe.json").exists(),
                     "region_recipe_sent": "--region-recipe" in arguments,
                     "edits_file": (directory / "result.strehl-edits.json").exists(),
                     "dots_file": (directory / "result.strehl-ground-spots.json").exists(),
                     "result_sha256": sha(directory / "result.tiff"), "engine": lines}
            print(label, json.dumps(entry)[:600], flush=True)
            report["runs"].append(entry)

        stack("no photograph open")
        _, s = snap()
        recipe = s["development"]
        recipe["global"]["contrast"] = 20.0
        recipe["global"]["vibrance"] = 50.0
        recipe["crop"] = {"min": [0.05, 0.05], "max": [0.95, 0.95]}
        print("set_develop", *call({"operation": "set_develop", "recipe": recipe}), flush=True)
        stack("photograph open, look and crop")
    finally:
        done = run("shutdown")
        print("shutdown", done.returncode, done.stdout.strip()[:120], flush=True)
        if pid:
            for _ in range(120):
                alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                       text=True).stdout
                if str(pid) not in alive:
                    print("process", pid, "gone", flush=True)
                    break
                time.sleep(1)
            else:
                print("process", pid, "STILL RUNNING", flush=True)
        (LOCK / "owner.txt").unlink(missing_ok=True)
        LOCK.rmdir()
    report["capture_listing_after"] = listing(capture)
    (work / "restack.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("capture listing", before, "->", report["capture_listing_after"])


if __name__ == "__main__":
    main()
