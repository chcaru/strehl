"""Lane relief: drive headless desktops of given builds on scratch copies of the owner's runs.

Built on lane spot-tool's desk.py and oldbuild.py. Every instance has a scratch LOCALAPPDATA, its own catalog (the
owner's record of the run, read only, remapped onto the scratch copy), a dead-end capture settings file and its own
output folder. Nothing of the owner's is written. Every process is shut down through the helper and seen gone.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\relief\scripts\strehl-control.py")
OWNER_CATALOG = Path(r"C:\Users\chris\AppData\Local\Strehl\projects.json")
LIB = Path(r"C:\Users\chris\Pictures\Strehl")
SCR = Path(r"C:\strehl-scratch\impl\relief")
PICS = {'harl': 'strehl-1795373067952-16708-0', 'scarab': 'strehl-1796501579584-8236-0',
        'moth': 'strehl-1796662060204-26336-0', 'weevil': 'strehl-1796502948836-8236-1'}


def sha(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def plain(value):
    return value[4:] if isinstance(value, str) and value.startswith("\\\\?\\") else value


def make_run(tag, run_dir):
    """A scratch copy of the owner's run folder: master, photograph, edits, logs (read only at the source)."""
    src = LIB / PICS[tag]
    run_dir.mkdir(parents=True)
    for name in ("master.tiff", "result.tiff", "result.strehl-edits.json", "render.log", "evidence.strehl",
                 "live.strehl"):
        if (src / name).exists():
            shutil.copyfile(src / name, run_dir / name)
    return run_dir


def make_catalog(tag, run_dir, path):
    data = json.loads(OWNER_CATALOG.read_text(encoding="utf-8"))
    owner_run = str(LIB / PICS[tag])
    record = [r for r in data["runs"] if plain(r["directory"]).lower() == owner_run.lower()]
    assert len(record) == 1
    record = json.loads(json.dumps(record[0]))
    for key in ("directory", "output", "log"):
        record[key] = plain(record[key]).replace(owner_run, str(run_dir))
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


def dead_end_settings(work):
    settings = work / "capture.json"
    settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                    "lan": "127.0.0.0/8", "receiver_config": str(work / "receiver.json")}),
                        encoding="utf-8")
    return settings


class Session:
    def __init__(self, exe, work, tag, run_dir):
        self.exe, self.work, self.run = Path(exe), Path(work), Path(run_dir)
        self.work.mkdir(parents=True)
        (self.work / "state").mkdir()
        (self.work / "out").mkdir()
        make_catalog(tag, self.run, self.work / "catalog.json")
        settings = dead_end_settings(self.work)
        code, out, err = ctl(self.exe, self.work, "launch", "--open-run", str(self.run), "--catalog",
                             str(self.work / "catalog.json"), "--output-dir", str(self.work / "out"),
                             "--capture-settings", str(settings), timeout=120)
        assert code == 0, (code, out, err)
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 240
        while not self.snapshot().get("photo_ready"):
            assert time.monotonic() < deadline, "photograph never ready"
            time.sleep(1.0)

    def snapshot(self):
        code, out, err = ctl(self.exe, self.work, "snapshot")
        assert code == 0, (code, err)
        data = json.loads(out)["data"]
        self.revision = data["revision"]
        return data["result"]

    def call(self, command):
        self.snapshot()
        path = self.work / "request.json"
        path.write_text(json.dumps({"expected_revision": self.revision, "command": command}), encoding="utf-8")
        code, out, err = ctl(self.exe, self.work, "call", "--request", str(path))
        try:
            reply = json.loads(out) if out.strip() else {"error": err}
        except json.JSONDecodeError:
            reply = {"raw": out, "stderr": err}
        return code, reply

    def export(self, name):
        code, reply = self.call({"operation": "export", "file_name": name, "format": "tiff",
                                 "color_space": "srgb", "hdr": False})
        assert code == 0, reply
        deadline = time.monotonic() + 600
        while True:
            found = [p for p in (self.run / (name + ".tiff"), *(self.work / "out").rglob(name + ".tiff"))
                     if p.exists()]
            if found and self.snapshot().get("export_capabilities", {}).get("busy") is not True:
                time.sleep(2.0)
                return found[0]
            assert time.monotonic() < deadline, "export never appeared"
            time.sleep(2.0)

    def close(self):
        time.sleep(3.0)
        code, out, err = ctl(self.exe, self.work, "shutdown", timeout=60)
        for _ in range(90):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f"shutdown exit {code}; process {self.pid} gone"
            time.sleep(1.0)
        return f"shutdown exit {code}; process {self.pid} STILL RUNNING"
