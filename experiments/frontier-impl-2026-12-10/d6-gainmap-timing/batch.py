"""Lane d6-gainmap round 5: the Export station's batch through the control interface (`export-ticked`), with
"Both in one file" presets at the owner's Web size and at full size, plus the station's screenshots before and after
the summary fix.

usage: python -I batch.py BEFORE_EXE AFTER_EXE WORK STEP [STEP ...]     (steps: setup, shots, batch)

Every instance is headless through scripts/strehl-control.py with a scratch LOCALAPPDATA, a scratch catalog made here
(one Saved run record on a scratch copy of the harlequin's run; the owner's catalog is not read), scratch presets made
here (the owner's recorded Web settings, the default HDR preset at full size, and an sRGB SDR twin of each; the owner's
presets are not read), a dead-end capture settings file and outputs in scratch. STREHL_* variables are stripped;
STREHL_GAIN_MAP=on is set where a step says so. Not the installed desktop, its receiver, the owner's settings,
presets, library or store.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\d6-timing\scripts\strehl-control.py")  # timing lane: main f80dbdd37's copy
OWNER_RUN = Path(r"C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0")
COPY = ("master.tiff", "result.tiff", "result.strehl-edits.json", "render.log", "evidence.strehl", "live.strehl")
WEB, WEB_SDR, FULL, FULL_SDR = ("%032x" % n for n in (1, 2, 3, 4))
WEB_SETTINGS = {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 0,
                "resize": {"long_edge": 2546, "filter": "mitchell"},
                "sharpen": {"amount": 0.5, "radius_px": 0.8, "threshold": 0.016}}
FULL_SETTINGS = {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 6}


def sdr(settings):
    return {**settings, "color_space": "srgb", "hdr": False}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def preset(id_, name, settings):
    return {"id": id_, "name": name, "enabled": True,
            "output": {"kind": "image", "settings": settings, "copyright": False, "description": False}}


def setup(work):
    run = work / "run"
    run.mkdir(parents=True)
    for name in COPY:
        shutil.copyfile(OWNER_RUN / name, run / name)
    for sub in ("state", "out", "pictures"):
        (work / sub).mkdir(exist_ok=True)
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    record = {"directory": str(run), "source": str(run), "output": str(run / "result.tiff"),
              "log": str(run / "render.log"), "label": "harlequin (lane copy)", "created": 1795373067,
              "status": "Saved", "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None,
              "workers": 1}
    (work / "catalog.json").write_text(json.dumps({"layout": {}, "runs": [record], "nodes": [], "selected": None,
                                                   "next_node_id": 1}, indent=2), encoding="utf-8")
    presets = {"version": 1, "template": "{subject}-{view}-{preset}", "presets": [
        preset(WEB, "Web", WEB_SETTINGS), preset(WEB_SDR, "Web SDR", sdr(WEB_SETTINGS)),
        preset(FULL, "Full", FULL_SETTINGS), preset(FULL_SDR, "Full SDR", sdr(FULL_SETTINGS))]}
    (work / "export-presets.json").write_text(json.dumps(presets, indent=1), encoding="utf-8")
    (work / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": [WEB, FULL]}),
                                                       encoding="utf-8")
    return {"run_sha": {n: sha(run / n) for n in ("master.tiff", "result.tiff", "result.strehl-edits.json")}}


class Desk:
    def __init__(self, exe, work, on, label):
        self.exe, self.work, self.on, self.label = exe, work, on, label
        self.run = work / "run"
        self.session = work / f"session-{label}"
        self.session.mkdir()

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
        while not (self.snapshot().get("photo_ready") and self.result["export_capabilities"]["station"]["loaded"]):
            assert time.monotonic() < deadline, "photograph or presets never ready"
            time.sleep(1.0)
        return self

    def snapshot(self):
        code, out, err = self.ctl("snapshot")
        assert code == 0, (code, err[-300:])
        data = json.loads(out)["data"]
        self.result = data["result"]
        return self.result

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

    def screenshot(self, png):
        copy = self.work / f"catalog-{self.label}.json"
        shutil.copyfile(self.work / "catalog.json", copy)
        code, out, err = self.ctl("screenshot", "--open-run", str(self.run), "--catalog", str(copy),
                                  "--capture-settings", str(self.work / "capture.json"), "--output-dir",
                                  str(self.work / "out"), "--route", "export", "--size", "1680x1050", "--png",
                                  str(png), timeout=300, session=False)
        return code, (out + err)[-300:]


def shots(before, after, work):
    out = {}
    for label, exe in (("before", before), ("after", after)):
        out[label] = Desk(exe, work, True, f"shot-{label}").screenshot(
            work / "pictures" / f"station-switch-on-{label}.png")
    return out


def batch(after, work):
    report = {}
    folder = work / "exports"
    d = Desk(after, work, True, "batch").launch()
    station = d.result["export_capabilities"]["station"]
    report["station_before"] = station
    report["destination"] = d.result["export_capabilities"]["destination"]
    started = time.monotonic()
    code, out, err = d.ctl("export-ticked", timeout=120)
    report["export_ticked"] = {"exit": code, "reply": out[-600:], "stderr": err[-300:]}
    assert code == 0, report
    deadline = time.monotonic() + 3600
    while True:
        time.sleep(5.0)
        station = d.snapshot()["export_capabilities"]["station"]
        if not station["running"]:
            break
        assert time.monotonic() < deadline, "the batch never ended"
    report["rough_wall_s"] = round(time.monotonic() - started, 1)
    report["station_after"] = station
    report["photo_history"] = d.result.get("photo_history")
    report["close"] = d.close()
    catalog = json.loads((work / "catalog.json").read_text(encoding="utf-8"))
    report["exports"] = [{"path": e["path"], "bytes": e["bytes"], "gain_map_field": "gain_map" in e["settings"],
                          "hdr": e["settings"]["hdr"], "resize": e["settings"].get("resize")}
                         for e in catalog.get("photo_exports", [])]
    marks = work / "catalog.gain-map.json"
    report["catalog_marks"] = json.loads(marks.read_text(encoding="utf-8")) if marks.exists() else None
    report["presets_marks"] = json.loads((work / "export-presets.gain-map.json").read_text(encoding="utf-8"))
    report["presets_file_names_gain_map"] = "gain_map" in (work / "export-presets.json").read_text(encoding="utf-8")
    report["written"] = sorted(p.name for p in folder.rglob("*") if p.is_file()) if folder.exists() else None
    report["destination_written"] = sorted(
        str(p) for p in Path(report["destination"] or work / "none").glob("*.avif")) \
        if report["destination"] else None
    return report


def main():
    before, after, work = (Path(a).resolve() for a in sys.argv[1:4])
    steps = sys.argv[4:]
    for step in steps:
        if step == "setup":
            result = setup(work)
        elif step == "shots":
            result = shots(before, after, work)
        elif step == "batch":
            result = batch(after, work)
        else:
            raise SystemExit(f"unknown step {step}")
        (work / f"report-{step}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(step, json.dumps(result, indent=1)[:4000])


if __name__ == "__main__":
    main()
