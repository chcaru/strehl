"""Review of lane avif-exif: does a desktop build read back a library whose exports another build wrote?

  python -I readback.py WORK NAME EXE DESK [--plant]

DESK: a finished desk.py folder (its state and run). Its state folder is copied to WORK\\NAME\\state (the
run and its exports are read in place, not copied). The build EXE renders its Export station offscreen
(strehl-control.py screenshot --open-run --export) over the copied catalog, with a scratch LOCALAPPDATA
and dead-end capture settings, into WORK\\NAME\\shot.png. With --plant, the copied catalog's first export
record gets a wrong SHA-256 first (a failing input: the station must not say every file is unchanged).
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HELPER = Path(__file__).resolve().parents[4] / "scripts" / "strehl-control.py"

work, name, exe, desk = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]).resolve()
plant = "--plant" in sys.argv
root = work / name
root.mkdir(parents=True)
shutil.copytree(desk / "state", root / "state")
for stale in (root / "state" / "Strehl").glob("catalog.json.headless-lock"):
    stale.unlink()
shutil.rmtree(root / "state" / "Strehl" / "agent-sessions", ignore_errors=True)
catalog = root / "state" / "Strehl" / "catalog.json"
data = json.loads(catalog.read_text(encoding="utf-8"))
if plant:
    data["photo_exports"][0]["sha256"] = "0" * 64
    catalog.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
(root / "capture.json").write_text(json.dumps({
    "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
    "receiver_config": str(root / "receiver.json")}), encoding="utf-8")
(root / "out").mkdir()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith("STREHL_")}
env["LOCALAPPDATA"] = str(root / "state")
env["XDG_STATE_HOME"] = str(root / "state")
cmd = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--timeout", "300", "screenshot",
       "--open-run", str(desk / "run"), "--catalog", str(catalog), "--export", "--png", str(root / "shot.png"),
       "--output-dir", str(root / "out"), "--capture-settings", str(root / "capture.json"), "--size", "1600x1000"]
done = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
print(json.dumps({"name": name, "exe": str(exe), "plant": plant, "records": len(data.get("photo_exports", [])),
                  "exit": done.returncode, "stdout": done.stdout[-400:], "stderr": done.stderr[-400:]}))
