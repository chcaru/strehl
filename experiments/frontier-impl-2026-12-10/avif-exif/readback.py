"""Lane avif-exif: does a build read back exports another build wrote? Reads the exports only.

  python -I readback.py EXE ARM OUT

ARM is a folder desk.py made (its run folder holds the exports, its state the catalog that records them).
The arm's state is copied to OUT\\state; EXE renders its Export station offscreen through
strehl-control.py screenshot (--open-run on the arm's run, --catalog on the copy, a dead-end capture
settings file, LOCALAPPDATA = OUT\\state), so its history rows show what EXE makes of each file. The
same check the desktop makes (verify_export: the file's size and SHA-256 against the record) is also
done here, for every recorded export. Prints one JSON line.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HELPER = Path(__file__).resolve().parents[3] / "scripts" / "strehl-control.py"


def main():
    exe, arm, out = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    out.mkdir(parents=True)
    shutil.copytree(arm / "state", out / "state")
    for lock in (out / "state" / "Strehl").glob("*.headless-lock"):
        lock.unlink()
    (out / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(out / "receiver.json")}), encoding="utf-8")
    catalog = json.loads((out / "state" / "Strehl" / "catalog.json").read_text(encoding="utf-8"))
    rows = []
    for e in catalog.get("photo_exports", []):
        p = Path(e["path"])
        data = p.read_bytes()
        rows.append({"file": p.name, "recorded_matches": (len(data), hashlib.sha256(data).hexdigest())
                     == (e["bytes"], e["sha256"])})
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(out / "state")
    env["XDG_STATE_HOME"] = str(out / "state")
    png = out / "export-station.png"
    cmd = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file", str(out / "ready.json"),
           "--timeout", "240", "screenshot", "--open-run", str(arm / "run"), "--catalog",
           str(out / "state" / "Strehl" / "catalog.json"), "--capture-settings", str(out / "capture.json"),
           "--export", "--size", "1600x2000", "--png", str(png)]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
    print(json.dumps({"exe": str(exe), "arm": str(arm), "screenshot_exit": r.returncode,
                      "stdout": r.stdout[-400:], "stderr": r.stderr[-400:], "png": str(png),
                      "records": rows}))


if __name__ == "__main__":
    main()
