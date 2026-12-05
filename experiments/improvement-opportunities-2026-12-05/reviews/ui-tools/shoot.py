"""Offscreen screenshots of the installed Strehl build from an isolated state copy.

Usage: python -I shoot.py SHOTS.json

Every child gets LOCALAPPDATA pointed at the scratch state folder, every STREHL_*
variable stripped, a fresh copy of the seed catalog files, a scratch capture
settings file and a scratch output folder. Only the child this script starts is
ever terminated.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\strehl-scratch\opps-2026-12-05\ui")
SEED = ROOT / "seed"
STATE = ROOT / "work" / "state"
APP_STATE = STATE / "Strehl"
OUT = ROOT / "work" / "out"
SHOTS = ROOT / "shots"
LOGS = ROOT / "work" / "logs"
EXE = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Strehl" / "Strehl.exe"
TIMEOUT = 150
SEED_FILES = ["projects.json", "depth-signatures.json", "export-presets.json",
              "develop-presets.json", "activities.json", "studio.json"]


def child_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(STATE)
    return env


def reset_state(empty):
    APP_STATE.mkdir(parents=True, exist_ok=True)
    for name in SEED_FILES:
        target = APP_STATE / name
        if target.exists():
            target.unlink()
        if empty and name in ("projects.json", "activities.json", "depth-signatures.json"):
            continue
        shutil.copyfile(SEED / name, target)
    for stale in APP_STATE.glob("*.lock"):
        try:
            stale.unlink()
        except OSError:
            pass
    capture = APP_STATE / "capture-scratch.json"
    capture.write_text(json.dumps({
        "controller": "", "pairing_key": "", "lan": "127.0.0.0/8",
        "receiver_config": str(STATE / "StrehlCaptureReceiver" / "receiver.json"),
    }), encoding="utf-8")
    return capture


def run_shot(shot, results):
    name = shot["name"]
    png = SHOTS / (name + ".png")
    if png.exists():
        results.write(json.dumps({"name": name, "state": "exists"}) + "\n")
        results.flush()
        return
    capture = reset_state(shot.get("empty", False))
    catalog = APP_STATE / "projects.json"
    size = shot.get("size", "1680x1050")
    command = [str(EXE), "--offscreen-screenshot", str(png), "--catalog", str(catalog),
               "--output-dir", str(OUT), "--capture-settings", str(capture), "--size", size]
    command += shot.get("args", [])
    env = child_env()
    for key, value in shot.get("env", {}).items():
        env[key] = value
    log_path = LOGS / (name + ".log")
    started = time.time()
    flags = 0x08000000 if os.name == "nt" else 0
    with log_path.open("ab") as log:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=subprocess.STDOUT, env=env, creationflags=flags)
        state = "ok"
        try:
            process.communicate(timeout=shot.get("timeout", TIMEOUT))
        except subprocess.TimeoutExpired:
            state = "timeout"
            taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            subprocess.run([taskkill, "/PID", str(process.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                           timeout=20, creationflags=flags)
            try:
                process.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                state = "timeout-unreaped"
    record = {"name": name, "state": state, "exit": process.returncode, "pid": process.pid,
              "seconds": round(time.time() - started, 1), "png": png.exists(),
              "args": shot.get("args", []), "size": size}
    results.write(json.dumps(record) + "\n")
    results.flush()
    print(json.dumps(record), flush=True)


def main():
    shots = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for folder in (OUT, SHOTS, LOGS, APP_STATE):
        folder.mkdir(parents=True, exist_ok=True)
    with (ROOT / "work" / "results.jsonl").open("a", encoding="utf-8") as results:
        for shot in shots:
            run_shot(shot, results)


if __name__ == "__main__":
    main()
