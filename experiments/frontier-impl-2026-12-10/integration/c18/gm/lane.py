"""Candidate 18 (candidate 17's gm/lane.py, scratch moved to c18). Candidate 17, check D: a copy of lane gain-map-on's lane.py; only the helper, scratch and presets paths changed.
In the scripts beside this one, "C16" is the base package (candidate 17's here) and "BRANCH" the candidate's.

Lane gain-map-on: shared helpers for the desktop checks (headless desktops through scripts/strehl-control.py).

Every desktop started here has a scratch LOCALAPPDATA (state, engine cache), a scratch catalog and presets made here,
a dead-end --capture-settings (controller 127.0.0.1:9) and outputs in scratch. Every STREHL_* variable is stripped;
STREHL_GAIN_MAP is set only where an arm names it. Not the installed desktop, its receiver, the owner's settings,
presets, library or store; the owner's run folders are only read, once, to make scratch copies.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py")
SCRATCH = Path(r"C:\strehl-scratch\impl\integration\c18\gm")
QUIET = Path(r"C:\strehl-scratch\impl\locks\quiet.flag")
OWNER_RUNS = {  # the earlier lane's three pictures (d6-gainmap.md); read only, copied once
    "harlequin": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0"),
    "scarab": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1796501579584-8236-0"),
    "moth": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0"),
}
COPY = ("master.tiff", "result.tiff", "result.strehl-edits.json", "render.log", "evidence.strehl", "live.strehl")
# The owner's presets file, copied once to scratch beforehand (only read there); every desktop here reads its own
# workspace's copy made from this one.
OWNER_PRESETS = SCRATCH / "owner-presets-copy.json"
WEB_SDR_ID = "%032x" % 0x5D5  # the SDR twin of the Web preset, added here
STALE_ID = "f" * 32  # a marked id with no preset: a save by a build that offers the choice drops it
# The time of writing: Exif DateTime ("2026:12:16 15:26:36") and, in a TIFF's XMP, xmp:CreateDate and
# xmp:ModifyDate ("2026-12-16T15:26:36"; the first comparison found 6 such bytes, tiffdiff.py).
DATE = re.compile(rb"\d{4}:\d\d:\d\d \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def quiet_wait():
    """Start nothing while the root's quiet flag exists."""
    while QUIET.exists():
        print("quiet flag present; waiting", flush=True)
        time.sleep(120)


def run_copy(name):
    """A scratch copy of one of the owner's runs, made once."""
    run = SCRATCH / "runs" / name
    if not run.exists():
        run.mkdir(parents=True)
        for f in COPY:
            shutil.copyfile(OWNER_RUNS[name] / f, run / f)
    return run


def owner_presets(enable_all_images=True, web_sdr=True):
    """The owner's presets file, copied: folders and per-photograph names removed; image presets ticked; the archive
    preset left as it is (off); an sRGB SDR twin of Web added."""
    presets = json.loads(OWNER_PRESETS.read_text(encoding="utf-8"))
    presets.pop("destinations", None)
    presets.pop("names", None)
    for p in presets["presets"]:
        if p["output"]["kind"] == "image" and enable_all_images:
            p["enabled"] = True
    if web_sdr:
        web = next(p for p in presets["presets"] if p["name"] == "Web")
        twin = json.loads(json.dumps(web))
        twin.update(id=WEB_SDR_ID, name="Web SDR")
        twin["output"]["settings"].update(color_space="srgb", hdr=False)
        presets["presets"].append(twin)
    return presets


def preset_id(presets, name):
    return next(p["id"] for p in presets["presets"] if p["name"] == name)


def workspace(work, runs, presets, marks=None):
    """A fresh scratch workspace: state, out, dead-end capture settings, a catalog with one Saved record per run,
    the presets file and, if given, the presets' marks file (as a build that offers the choice writes it)."""
    work.mkdir(parents=True)
    for sub in ("state", "out", "pictures"):
        (work / sub).mkdir()
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    records = [{"directory": str(run), "source": str(run), "output": str(run / "result.tiff"),
                "log": str(run / "render.log"), "label": f"{run.name} (lane copy)", "created": 1795373067 + i,
                "status": "Saved", "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None,
                "workers": 1} for i, run in enumerate(runs)]
    (work / "catalog.json").write_text(json.dumps({"layout": {}, "runs": records, "nodes": [], "selected": None,
                                                   "next_node_id": 1}, indent=2), encoding="utf-8")
    (work / "export-presets.json").write_text(json.dumps(presets, indent=2), encoding="utf-8")
    if marks is not None:
        (work / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": sorted(marks)}),
                                                           encoding="utf-8")


def state_files(work):
    """SHA-256 of every state file beside the catalog (catalog, presets and their marks files)."""
    names = ("catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json")
    return {n: (sha(work / n) if (work / n).exists() else None) for n in names}


class Desk:
    def __init__(self, exe, work, label, gain_map=None):
        """gain_map: None leaves STREHL_GAIN_MAP unset (the build's default); a string sets it."""
        self.exe, self.work, self.label, self.gain_map = Path(exe), work, label, gain_map
        self.session = work / f"session-{label}"
        self.session.mkdir()
        self.pid = None

    def env(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
        env["LOCALAPPDATA"] = str(self.work / "state")
        env["XDG_STATE_HOME"] = str(self.work / "state")
        env["XDG_CACHE_HOME"] = str(self.work / "state")
        if self.gain_map is not None:
            env["STREHL_GAIN_MAP"] = self.gain_map
        return env

    def ctl(self, *args, timeout=60, session=True):
        command = [sys.executable, "-I", str(HELPER), "--exe", str(self.exe)]
        if session:
            command += ["--session-file", str(self.session / "ready.json")]
        command += ["--timeout", str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=self.env(), timeout=timeout + 120)
        return done.returncode, done.stdout, done.stderr

    def launch(self, run):
        code, out, err = self.ctl("launch", "--open-run", str(run), "--catalog", str(self.work / "catalog.json"),
                                  "--output-dir", str(self.work / "out"), "--capture-settings",
                                  str(self.work / "capture.json"), timeout=180)
        if code != 0:
            raise RuntimeError(f"launch exit {code}: {out[-500:]} {err[-500:]}")
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 300
        while not (self.snapshot().get("photo_ready") and self.result["export_capabilities"]["station"]["loaded"]):
            if time.monotonic() > deadline:
                raise RuntimeError("photograph or presets never ready")
            time.sleep(1.0)
        time.sleep(3.0)  # the history check runs on a worker; let it land
        return self.snapshot()

    def snapshot(self):
        # Candidate 17: a failed snapshot is tried twice more, 3 s apart, and the helper's own reply is kept (the
        # first run of ident.py lost arm B to one "snapshot exit 1" with nothing on stderr, under the suites' load).
        for attempt in range(3):
            code, out, err = self.ctl("snapshot")
            if code == 0:
                break
            print(f"snapshot exit {code} (attempt {attempt + 1}): {out[-300:]} {err[-300:]}", flush=True)
            time.sleep(3.0)
        if code != 0:
            raise RuntimeError(f"snapshot exit {code}: {out[-300:]} {err[-300:]}")
        self.result = json.loads(out)["data"]["result"]
        return self.result

    def export_ticked(self, deadline_s=1800):
        code, out, err = self.ctl("export-ticked", timeout=120)
        if code != 0:
            raise RuntimeError(f"export-ticked exit {code}: {out[-400:]} {err[-300:]}")
        started = time.monotonic()
        while True:
            time.sleep(2.0)
            station = self.snapshot()["export_capabilities"]["station"]
            if not station["running"]:
                return code, station
            if time.monotonic() - started > deadline_s:
                raise TimeoutError("the batch ran too long")

    def close(self):
        if self.pid is None:
            return "never launched"
        time.sleep(2.0)
        code, out, err = self.ctl("shutdown", timeout=60)
        for _ in range(90):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                pid, self.pid = self.pid, None
                return f"shutdown exit {code}; process {pid} gone"
            time.sleep(1.0)
        subprocess.run(["taskkill", "/PID", str(self.pid), "/F"], capture_output=True)
        return f"shutdown exit {code}; process {self.pid} did not exit, stopped by its pid"

    def screenshot(self, run, png, catalog):
        code, out, err = self.ctl("screenshot", "--open-run", str(run), "--catalog", str(catalog),
                                  "--capture-settings", str(self.work / "capture.json"), "--output-dir",
                                  str(self.work / "out"), "--route", "export", "--size", "1680x1050", "--png",
                                  str(png), timeout=300, session=False)
        return code, (out + err)[-400:]


def new_files(run, before):
    return sorted(p for p in run.iterdir() if p.is_file() and p.name not in before)


def same_but_dates(a, b):
    """Whether two files are equal byte for byte except inside Exif date-time strings at the same offsets.
    Returns (verdict, detail)."""
    x, y = Path(a).read_bytes(), Path(b).read_bytes()
    if len(x) != len(y):
        return False, f"sizes {len(x)} and {len(y)}"
    if x == y:
        return True, "identical"
    dates = [(m.start(), m.end()) for m in DATE.finditer(x)]
    dates_y = [(m.start(), m.end()) for m in DATE.finditer(y)]
    if dates != dates_y:
        return False, "date strings at different offsets"
    diff = [i for i in range(len(x)) if x[i] != y[i]] if len(x) < 1 << 16 else None
    if diff is None:  # large files: compare in blocks, then bytes only in differing blocks
        diff = []
        for start in range(0, len(x), 1 << 16):
            if x[start:start + (1 << 16)] != y[start:start + (1 << 16)]:
                diff += [i for i in range(start, min(len(x), start + (1 << 16))) if x[i] != y[i]]
    outside = [i for i in diff if not any(s <= i < e for s, e in dates)]
    return (not outside), f"{len(diff)} bytes differ, {len(outside)} outside {len(dates)} date strings"
