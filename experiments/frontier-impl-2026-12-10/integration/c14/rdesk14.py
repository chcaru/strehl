"""Review of lane d6-gainmap's desktop work (53f19a312..282c0711f): headless desktops through scripts/strehl-control.py.

usage: python -I rdesk.py NEW_EXE C10_EXE C7_EXE WORK STEP [STEP ...]

Every instance: a scratch LOCALAPPDATA, a scratch catalog made here (one Saved run record pointing at a scratch copy
of the harlequin's run; the owner's catalog is not read), scratch presets made here (an AVIF Rec.2020 HDR Web preset
at the owner's recorded Web settings, id ...01, and the default HDR preset, id ...02), a dead-end capture settings
file, outputs in scratch. STREHL_* variables are stripped; STREHL_GAIN_MAP=on only where a step says so.
Steps write WORK/report-<step>.json. Not the installed desktop, its receiver, the owner's settings, presets or store.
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
WEB = "%032x" % 1
HDRP = "%032x" % 2
WEB_SETTINGS = {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 0,
                "resize": {"long_edge": 2546, "filter": "mitchell"},
                "sharpen": {"amount": 0.5, "radius_px": 0.8, "threshold": 0.016}}


def sha(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def setup(work, run):
    (work / "state").mkdir(parents=True, exist_ok=True)
    (work / "out").mkdir(exist_ok=True)
    (work / "pictures").mkdir(exist_ok=True)
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    record = {"directory": str(run), "source": str(run), "output": str(run / "result.tiff"),
              "log": str(run / "render.log"), "label": "harlequin (review copy)", "created": 1795373067,
              "status": "Saved", "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None,
              "workers": 1}
    (work / "catalog.json").write_text(json.dumps({"layout": {}, "runs": [record], "nodes": [], "selected": None,
                                                   "next_node_id": 1}, indent=2), encoding="utf-8")
    presets = {"version": 1, "template": "{subject}-{view}-{preset}", "presets": [
        {"id": WEB, "name": "Web", "enabled": True,
         "output": {"kind": "image", "settings": WEB_SETTINGS, "copyright": False, "description": False}},
        {"id": HDRP, "name": "HDR", "enabled": False,
         "output": {"kind": "image", "settings": {"format": "avif", "color_space": "rec2020", "hdr": True},
                    "copyright": False, "description": False}}]}
    (work / "export-presets.json").write_text(json.dumps(presets, indent=1), encoding="utf-8")
    (work / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": [WEB]}), encoding="utf-8")


class Desk:
    def __init__(self, exe, work, on, label):
        self.exe, self.work, self.on, self.label = exe, work, on, label
        self.run = work / "run"
        self.session = work / f"session-{label}"
        self.session.mkdir(exist_ok=False)

    def env(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
        env["LOCALAPPDATA"] = str(self.work / "state")
        env["XDG_STATE_HOME"] = str(self.work / "state")
        if self.on:
            env["STREHL_GAIN_MAP"] = "on"
        return env

    def ctl(self, *args, timeout=60, session=True):
        command = [sys.executable, "-I", str(HELPER), "--exe", str(self.exe)]
        if session:
            command += ["--session-file", str(self.session / "ready.json")]
        command += ["--timeout", str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=self.env(), timeout=timeout + 120)
        return done.returncode, done.stdout, done.stderr

    def launch(self):
        code, out, err = self.ctl("launch", "--open-run", str(self.run), "--catalog", str(self.work / "catalog.json"),
                                  "--output-dir", str(self.work / "out"), "--capture-settings",
                                  str(self.work / "capture.json"), timeout=180)
        assert code == 0, (code, out[-500:], err[-500:])
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 300
        while not self.snapshot().get("photo_ready"):
            assert time.monotonic() < deadline, "photograph never ready"
            time.sleep(1.0)
        return self

    def snapshot(self):
        code, out, err = self.ctl("snapshot")
        assert code == 0, (code, err[-300:])
        data = json.loads(out)["data"]
        self.revision = data["revision"]
        return data["result"]

    def call(self, command):
        self.snapshot()
        path = self.session / "request.json"
        path.write_text(json.dumps({"expected_revision": self.revision, "command": command}), encoding="utf-8")
        code, out, err = self.ctl("call", "--request", str(path), timeout=120)
        try:
            reply = json.loads(out) if out.strip() else {"error": err[-400:]}
        except json.JSONDecodeError:
            reply = {"raw": out[-400:], "stderr": err[-400:]}
        return code, reply

    def export(self, name, **options):
        code, reply = self.call({"operation": "export", "file_name": name, **options})
        if code != 0:
            return code, reply, None
        suffix = {"avif": ".avif", "tiff": ".tiff", "png": ".png", "jpeg": ".jpg"}[options["format"]]
        deadline = time.monotonic() + 1200
        found = self.run / (name + suffix)
        while True:
            if found.exists() and self.snapshot().get("export_capabilities", {}).get("busy") is not True:
                time.sleep(3.0)
                return code, reply, found
            assert time.monotonic() < deadline, "export never appeared"
            time.sleep(2.0)

    def close(self):
        time.sleep(2.0)
        code, out, err = self.ctl("shutdown", timeout=60)
        for _ in range(90):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f"shutdown exit {code}; process {self.pid} gone"
            time.sleep(1.0)
        subprocess.run(["taskkill", "/PID", str(self.pid), "/F"], capture_output=True)
        return f"shutdown exit {code}; process {self.pid} did not exit, stopped by pid"

    def screenshot(self, png, extra=()):
        copy = self.work / f"catalog-{self.label}.json"
        shutil.copyfile(self.work / "catalog.json", copy)
        code, out, err = self.ctl("screenshot", "--open-run", str(self.run), "--catalog", str(copy),
                                  "--capture-settings", str(self.work / "capture.json"), "--output-dir",
                                  str(self.work / "out"), "--route", "export", "--size", "1680x1050", "--png",
                                  str(png), *extra, timeout=300, session=False)
        return code, (out + err)[-600:]


def files(work):
    run = work / "run"
    names = ["catalog.json", "catalog.gain-map.json", "export-presets.json", "export-presets.gain-map.json"]
    out = {n: sha(work / n) for n in names}
    out["edits"] = sha(run / "result.strehl-edits.json")
    for f in sorted(run.glob("*.avif")) + sorted(run.glob("*.tiff")):
        if f.name not in ("master.tiff", "result.tiff"):
            out[f.name] = sha(f)
    return out


def catalog_exports(work):
    data = json.loads((work / "catalog.json").read_text(encoding="utf-8"))
    return [{"id": e["id"], "path": Path(e["path"]).name, "format": e["settings"]["format"],
             "hdr": e["settings"].get("hdr"), "has_gain_map_field": "gain_map" in e["settings"]}
            for e in data.get("photo_exports", [])]


def text(path):
    path = Path(path)
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else None


def main():
    new, c10, c7, work = (Path(a).resolve() for a in sys.argv[1:5])
    steps = sys.argv[5:]
    rep = {}
    if "setup" in steps:
        setup(work, work / "run")
        rep["start"] = files(work)
    if "shots" in steps:
        for on in (False, True):
            d = Desk(new, work, on, f"shot-{'on' if on else 'off'}")
            rep[f"shot_{'on' if on else 'off'}"] = d.screenshot(work / "pictures" / f"station-switch-{'on' if on else 'off'}.png")
        rep["after_shots"] = files(work)
    if "n1" in steps:   # switch on: one-file, SDR and HDR, full size, the owner's quality 100 (speed 6 for time)
        d = Desk(new, work, True, "n1").launch()
        r = {}
        time.sleep(10)
        r["frame_performance_idle"] = d.snapshot().get("frame_performance")
        for name, opts in (("n1-both", {"format": "avif", "hdr": True, "gain_map": True, "quality": 100, "speed": 6}),
                           ("n1-sdr", {"format": "avif", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 6}),
                           ("n1-hdr", {"format": "avif", "hdr": True, "quality": 100, "speed": 6})):
            code, reply, path = d.export(name, **opts)
            r[name] = {"exit": code, "reply": json.dumps(reply)[:300], "sha": sha(path) if path else None}
        r["close"] = d.close()
        r["exports"] = catalog_exports(work)
        r["catalog_marks"] = text(work / "catalog.gain-map.json")
        r["files"] = files(work)
        rep["n1"] = r
    if "n0" in steps:   # switch unset after a session with it on: marks files present
        before = files(work)
        d = Desk(new, work, False, "n0").launch()
        r = {}
        time.sleep(10)
        r["frame_performance_idle"] = d.snapshot().get("frame_performance")
        code, reply, path = d.export("n0-refused", format="avif", hdr=True, gain_map=True)
        r["refused"] = {"exit": code, "reply": json.dumps(reply)[:300], "file": str(path) if path else None}
        code, reply, path = d.export("n0-hdr", format="avif", hdr=True, quality=90, speed=10)
        r["hdr"] = [code, sha(path) if path else None]
        code, reply, path = d.export("n0-tiff", format="tiff", color_space="srgb", hdr=False)
        r["tiff"] = [code, sha(path) if path else None]
        r["close"] = d.close()
        after = files(work)
        r["marks_files_unchanged"] = {k: before[k] == after[k] for k in ("catalog.gain-map.json", "export-presets.gain-map.json")}
        r["presets_unchanged"] = before["export-presets.json"] == after["export-presets.json"]
        r["exports"] = catalog_exports(work)
        r["catalog_mentions_gain_map"] = "gain_map" in (text(work / "catalog.json") or "")
        rep["n0"] = r
    c13 = Path(os.environ["C13_EXE"]).resolve() if os.environ.get("C13_EXE") else None
    for label, exe in (("c10", c10), ("c7", c7), ("c13", c13)):
        if label not in steps:
            continue
        before = files(work)
        d = Desk(exe, work, False, label).launch()
        r = {}
        snap = d.snapshot()
        r["warnings"] = {k: snap.get(k) for k in ("warnings", "edit_warnings", "catalog_error", "load_error")}
        if label in ("c10", "c13"):
            code, reply, path = d.export(f"{label}-hdr", format="avif", hdr=True, quality=90, speed=10)
            r["hdr"] = [code, sha(path) if path else None]
            code, reply, path = d.export(f"{label}-tiff", format="tiff", color_space="srgb", hdr=False)
            r["tiff"] = [code, sha(path) if path else None]
        recipe = snap["development"]
        recipe["global"]["exposure"] = round(recipe["global"]["exposure"] + 0.1, 2)
        code, reply = d.call({"operation": "set_develop", "recipe": recipe})
        r["edit"] = [code, json.dumps(reply)[:200]]
        code, reply, path = d.export(f"by-{label}", format="tiff", color_space="srgb", hdr=False)
        r["export"] = [code, str(path) if path else None]
        r["close"] = d.close()
        after = files(work)
        r["marks_files_unchanged"] = {k: before[k] == after[k] for k in ("catalog.gain-map.json", "export-presets.gain-map.json")}
        r["presets_unchanged"] = before["export-presets.json"] == after["export-presets.json"]
        r["earlier_files_unchanged"] = all(before[k] == after.get(k) for k in before if k.endswith((".avif", ".tiff")))
        r["exports"] = catalog_exports(work)
        rep[label] = r
    if "n2" in steps:
        d = Desk(new, work, True, "n2").launch()
        snap = d.snapshot()
        cat = json.loads((work / "catalog.json").read_text(encoding="utf-8"))
        rep["n2_paths_exist"] = {Path(e["path"]).name: Path(e["path"]).exists() for e in cat.get("photo_exports", [])}
        rep["n2_station"] = {k: snap.get("export_capabilities", {}).get(k) for k in ("history", "exports")}
        rep["n2"] = {"exposure": snap["development"]["global"]["exposure"], "close": d.close(),
                     "exports": catalog_exports(work), "catalog_marks": text(work / "catalog.gain-map.json"),
                     "files": files(work)}
        d = Desk(new, work, True, "shot-n2")
        rep["shot_n2"] = d.screenshot(work / "pictures" / "station-switch-on-after-old-builds.png")
    out = work / f"report-{'-'.join(steps)}.json"
    out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=1)[:5000])


if __name__ == "__main__":
    main()
