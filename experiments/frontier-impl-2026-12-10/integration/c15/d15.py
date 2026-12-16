"""Candidate 15 (integration): the lane relief's round 3 desk.py with the packaged builds, the helper from the integration
worktree, and run copies made from the lane's master copies (C:\\strehl-scratch\\impl\\relief\\photos, read only).

The review's desk.py, paths changed (itself adapted from round 1's rdesk.py). Every instance has a scratch LOCALAPPDATA, its own catalog
(the owner's record of the run, read only, remapped onto the scratch copy), a dead-end capture settings file, its
own output folder and, when asked, a copy of the owner's export presets beside its catalog. Nothing of the
owner's is written. Every process is shut down through the helper and seen gone.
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
PHOTOS = Path(r"C:\strehl-scratch\impl\relief\photos")
OWNER_STATE = Path(r"C:\Users\chris\AppData\Local\Strehl")
OWNER_CATALOG = OWNER_STATE / "projects.json"
LIB = Path(r"C:\Users\chris\Pictures\Strehl")
PICS = {'harl': 'strehl-1795373067952-16708-0', 'scarab': 'strehl-1796501579584-8236-0',
        'moth': 'strehl-1796662060204-26336-0', 'weevil': 'strehl-1796502948836-8236-1'}
EXE = {'c7': Path(r"C:\strehl-scratch\impl\integration\c7\package\Strehl.exe"),
       'c10': Path(r"C:\strehl-scratch\impl\integration\c10\package\Strehl.exe"),
       'c13': Path(r"C:\strehl-scratch\impl\integration\c13\package\Strehl.exe"),
       'c14': Path(r"C:\strehl-scratch\impl\integration\c14\package\Strehl.exe"),
       'c15': Path(r"C:\strehl-scratch\impl\integration\c15\package\Strehl.exe")}


def sha(path):
    path = Path(path)
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def plain(value):
    return value[4:] if isinstance(value, str) and value.startswith("\\\\?\\") else value


def desk_plain_eq(a, b):
    return plain(a).lower() == plain(b).lower()


def make_run(tag, run_dir):
    """The master and edits from the lane's copies; the rest of the run (result, log, evidence) from the owner's
    library, read only."""
    src = LIB / PICS[tag]
    run_dir.mkdir(parents=True)
    for name in ("master.tiff", "result.strehl-edits.json"):
        shutil.copyfile(PHOTOS / tag / name, run_dir / name)
    for name in ("result.tiff", "render.log", "evidence.strehl", "live.strehl"):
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


def env_for(work, extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    env.update(extra or {})
    return env


def ctl(exe, work, *args, timeout=60, extra=None):
    command = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file",
               str(work / "ready.json"), "--timeout", str(min(timeout, 300)), *args]
    done = subprocess.run(command, capture_output=True, text=True, env=env_for(work, extra), timeout=timeout + 60)
    return done.returncode, done.stdout, done.stderr


def dead_end_settings(work):
    settings = work / "capture.json"
    settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                    "lan": "127.0.0.0/8", "receiver_config": str(work / "receiver.json")}),
                        encoding="utf-8")
    return settings


class Session:
    def __init__(self, exe, work, tag, run_dir, extra=None, presets=False, ready=True):
        self.exe, self.work, self.run, self.extra = Path(exe), Path(work), Path(run_dir), extra
        self.work.mkdir(parents=True, exist_ok=True)
        (self.work / "state").mkdir(exist_ok=True)
        (self.work / "out").mkdir(exist_ok=True)
        make_catalog(tag, self.run, self.work / "catalog.json")
        if presets and not (self.work / "export-presets.json").exists():
            shutil.copyfile(OWNER_STATE / "export-presets.json", self.work / "export-presets.json")
        settings = dead_end_settings(self.work)
        code, out, err = ctl(self.exe, self.work, "launch", "--open-run", str(self.run), "--catalog",
                             str(self.work / "catalog.json"), "--output-dir", str(self.work / "out"),
                             "--capture-settings", str(settings), timeout=120, extra=extra)
        assert code == 0, (code, out, err)
        self.pid = json.loads(out)["data"]["pid"]
        if ready:
            deadline = time.monotonic() + 300
            while not self.snapshot().get("photo_ready"):
                assert time.monotonic() < deadline, "photograph never ready"
                time.sleep(1.0)

    def snapshot(self):
        code, out, err = ctl(self.exe, self.work, "snapshot", extra=self.extra)
        assert code == 0, (code, err)
        data = json.loads(out)["data"]
        self.revision = data["revision"]
        return data["result"]

    def call(self, command, timeout=60):
        self.snapshot()
        path = self.work / "request.json"
        path.write_text(json.dumps({"expected_revision": self.revision, "command": command}), encoding="utf-8")
        code, out, err = ctl(self.exe, self.work, "call", "--request", str(path), timeout=timeout, extra=self.extra)
        try:
            reply = json.loads(out) if out.strip() else {"error": err}
        except json.JSONDecodeError:
            reply = {"raw": out, "stderr": err}
        return code, reply

    def wait_idle(self, limit=900):
        deadline = time.monotonic() + limit
        while True:
            snap = self.snapshot()
            caps = snap.get("export_capabilities", {})
            if caps.get("busy") is not True and not (caps.get("station") or {}).get("running"):
                return snap
            assert time.monotonic() < deadline, "export never finished"
            time.sleep(2.0)

    def export(self, name, fmt, extra_fields=None, limit=900):
        command = {"operation": "export", "file_name": name, "format": fmt}
        command.update(extra_fields or {})
        code, reply = self.call(command)
        assert code == 0, reply
        deadline = time.monotonic() + limit
        while True:
            found = [p for p in (*self.run.glob(name + ".*"), *(self.work / "out").rglob(name + ".*")) if p.is_file()]
            if found and self.snapshot().get("export_capabilities", {}).get("busy") is not True:
                time.sleep(2.0)
                return found[0]
            assert time.monotonic() < deadline, "export never appeared"
            time.sleep(2.0)

    def close(self):
        time.sleep(3.0)
        code, out, err = ctl(self.exe, self.work, "shutdown", timeout=60, extra=self.extra)
        for _ in range(120):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f"shutdown exit {code}; process {self.pid} gone"
            time.sleep(1.0)
        return f"shutdown exit {code}; process {self.pid} STILL RUNNING"


def make_catalog_many(runs, path):
    """One scratch catalog holding several run copies, each under a copy of its own stack node and the
    stack's subject and project (the owner's catalog, read only). Returns {tag: stack id}."""
    owner = json.loads(OWNER_CATALOG.read_text(encoding='utf-8'))
    records, nodes, stack_of = [], [], {}
    for t, d in runs.items():
        src = str(LIB / PICS[t])
        rec = [r for r in owner['runs'] if plain(r['directory']).lower() == src.lower()][0]
        rec = json.loads(json.dumps(rec))
        for key in ('directory', 'output', 'log'):
            rec[key] = plain(rec[key]).replace(src, str(d))
        records.append(rec)
        node = [n for n in owner['nodes'] if any(desk_plain_eq(r, src) for r in (n.get('revisions') or []))][0]
        node = json.loads(json.dumps(node))
        node['revisions'] = [rec['directory']]
        up, chain = node, []
        while up.get('parent') is not None:
            up = [n for n in owner['nodes'] if n['id'] == up['parent']][0]
            chain.append(json.loads(json.dumps(up)))
        for n in [node] + chain:
            if n['kind'] != 'Stack':
                n['revisions'] = []
            if all(m['id'] != n['id'] for m in nodes):
                nodes.append(n)
        stack_of[t] = node['id']
    catalog = {'format': owner.get('format'), 'layout': owner.get('layout', {}), 'runs': records,
               'nodes': nodes, 'selected': None, 'next_node_id': max(n['id'] for n in nodes) + 1}
    path.write_text(json.dumps(catalog, indent=2), encoding='utf-8')
    return stack_of
