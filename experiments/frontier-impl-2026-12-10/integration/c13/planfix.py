"""The Capture plan of the lane's fixture (`--capture-fixture plan+readout`, the fixture of step-thin's tests),
read from a headless packaged desktop through the control helper, for a comparison between builds.

usage: python -I planfix.py EXE WORK [FIXTURE]  (default plan+readout)
WORK is fresh: LOCALAPPDATA, the catalog, a dead-end capture settings file (plan.step off: no capture-plan.json)
and the outputs live there. Writes WORK/snapshot.json (the whole snapshot's result) and WORK/capture.json.
The instance is shut down through the helper and its process checked gone.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py")


def main():
    exe, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    fixture = sys.argv[3] if len(sys.argv) > 3 else "plan+readout"
    work.mkdir(parents=True)
    (work / "state").mkdir()
    (work / "out").mkdir()
    (work / "settings").mkdir()
    settings = work / "settings" / "capture.json"
    settings.write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "settings" / "receiver.json")}), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    pointer = work / "ready.json"
    cmd = [str(exe), "--headless", "--agent-session-out", str(pointer), "--catalog", str(work / "catalog.json"),
           "--output-dir", str(work / "out"), "--capture", "--capture-settings", str(settings),
           "--capture-fixture", fixture]
    with open(work / "desktop.log", "ab") as log:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env,
                             creationflags=0x08000000)
    try:
        for _ in range(600):
            if pointer.exists():
                break
            assert p.poll() is None, "desktop exited"
            time.sleep(0.1)
        time.sleep(3.0)

        def ctl(*args):
            r = subprocess.run([sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file", str(pointer),
                                "--timeout", "60", *args], capture_output=True, text=True, env=env, timeout=120)
            return r.returncode, r.stdout, r.stderr

        snap = None
        for _ in range(30):
            code, out, err = ctl("snapshot")
            if code == 0:
                snap = json.loads(out)["data"]["result"]
                if snap.get("capture"):
                    break
            time.sleep(1.0)
        (work / "snapshot.json").write_text(json.dumps(snap, indent=1, sort_keys=True), encoding="utf-8")
        (work / "capture.json").write_text(json.dumps(snap.get("capture"), indent=1, sort_keys=True),
                                           encoding="utf-8")
        code, out, err = ctl("shutdown")
        print("shutdown", code, out.strip()[:200], err.strip()[:200], flush=True)
    finally:
        try:
            p.wait(timeout=60)
            print("process", p.pid, "gone", flush=True)
        except subprocess.TimeoutExpired:
            p.kill()
            print("process", p.pid, "KILLED after the shutdown timed out", flush=True)


if __name__ == "__main__":
    main()
