"""Review of lane site-sdr: real HDR + SDR exports from the packaged candidate 13, for the stale-pair guard.

usage: python -I desk.py WORK STEP [STEP ...]
steps: setup | pair | hdr-only | sdr-only | edit-sdr-only

Every instance is headless, started through scripts/strehl-control.py, with a scratch LOCALAPPDATA
(WORK\\state), a scratch catalog at WORK\\state\\Strehl\\projects.json (so the site build can read it as
"Strehl's history" with LOCALAPPDATA=WORK\\state), scratch presets beside it, a dead-end capture settings
file, and one Saved run record on a scratch copy of the white scarab's run (WORK\\run). STREHL_* variables
are stripped. Not the installed desktop, its receiver, the owner's settings, presets, library or store.
After the method of experiments/frontier-impl-2026-12-10/d6-gainmap/round5/scripts/batch.py.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

EXE = Path(r"C:\strehl-scratch\impl\integration\c13\package\Strehl.exe")
HELPER = Path(r"C:\dev\blog\death-of-software\projects\strehl\scripts\strehl-control.py")
HDR, SDR = "%032x" % 1, "%032x" % 2
HDR_SETTINGS = {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 6}
SDR_SETTINGS = {"format": "avif", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 6}


def state(work):
    return work / "state" / "Strehl"


def write_presets(work, hdr_on, sdr_on):
    presets = {"version": 1, "template": "{subject}-{view}-{preset}", "presets": [
        {"id": HDR, "name": "HDR", "enabled": hdr_on,
         "output": {"kind": "image", "settings": HDR_SETTINGS, "copyright": False, "description": False}},
        {"id": SDR, "name": "SDR", "enabled": sdr_on,
         "output": {"kind": "image", "settings": SDR_SETTINGS, "copyright": False, "description": False}}]}
    path = state(work) / "export-presets.json"
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        presets["destinations"] = old.get("destinations", {})
        presets["names"] = old.get("names", {})
    path.write_text(json.dumps(presets, indent=1), encoding="utf-8")


def setup(work):
    run = work / "run"
    assert (run / "result.tiff").is_file()
    state(work).mkdir(parents=True)
    (work / "out").mkdir()
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    record = {"directory": str(run), "source": str(run), "output": str(run / "result.tiff"),
              "log": str(run / "render.log"), "label": "white scarab (review copy)", "created": 1794242079,
              "status": "Saved", "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None,
              "workers": 1}
    (state(work) / "catalog.json").write_text(json.dumps(
        {"layout": {}, "runs": [record], "nodes": [], "selected": None, "next_node_id": 1}, indent=2),
        encoding="utf-8")
    write_presets(work, True, True)
    return {"ok": True}


class Desk:
    def __init__(self, work, label):
        self.work = work
        self.session = work / f"session-{label}"
        self.session.mkdir()

    def env(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
        env["LOCALAPPDATA"] = str(self.work / "state")
        env["XDG_STATE_HOME"] = str(self.work / "state")
        return env

    def ctl(self, *args, timeout=60):
        command = [sys.executable, "-I", str(HELPER), "--exe", str(EXE),
                   "--session-file", str(self.session / "ready.json"), "--timeout", str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=self.env(), timeout=timeout + 120)
        return done.returncode, done.stdout, done.stderr

    def launch(self):
        code, out, err = self.ctl("launch", "--open-run", str(self.work / "run"), "--catalog",
                                  str(state(self.work) / "catalog.json"), "--output-dir", str(self.work / "out"),
                                  "--capture-settings", str(self.work / "capture.json"), timeout=180)
        assert code == 0, (code, out[-500:], err[-500:])
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 600
        while not (self.snapshot().get("photo_ready") and self.result["export_capabilities"]["station"]["loaded"]):
            assert time.monotonic() < deadline, "photograph or presets never ready"
            time.sleep(2.0)
        return self

    def snapshot(self):
        code, out, err = self.ctl("snapshot")
        assert code == 0, (code, err[-300:])
        self.result = json.loads(out)["data"]["result"]
        return self.result

    def close(self):
        time.sleep(2.0)
        code, out, err = self.ctl("shutdown", timeout=60)
        for _ in range(120):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {self.pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(self.pid) not in alive:
                return f"shutdown exit {code}; process {self.pid} gone"
            time.sleep(1.0)
        subprocess.run(["taskkill", "/PID", str(self.pid), "/F"], capture_output=True)
        return f"shutdown exit {code}; process {self.pid} did not exit, stopped by pid"


def batch(work, label, hdr_on, sdr_on, exposure=None):
    write_presets(work, hdr_on, sdr_on)
    if exposure is not None:
        edits = work / "run" / "result.strehl-edits.json"
        data = json.loads(edits.read_text(encoding="utf-8"))
        data["global"]["exposure"] = exposure
        edits.write_text(json.dumps(data, indent=2), encoding="utf-8")
    report = {}
    d = Desk(work, label).launch()
    report["destination"] = d.result["export_capabilities"]["destination"]
    report["ticked"] = [p for p in d.result["export_capabilities"]["station"].get("presets", [])][:4] \
        if isinstance(d.result["export_capabilities"]["station"].get("presets"), list) else None
    code, out, err = d.ctl("export-ticked", timeout=120)
    report["export_ticked"] = {"exit": code, "reply": out[-600:], "stderr": err[-300:]}
    if code == 0:
        deadline = time.monotonic() + 3600
        while True:
            time.sleep(5.0)
            station = d.snapshot()["export_capabilities"]["station"]
            if not station["running"]:
                break
            assert time.monotonic() < deadline, "the batch never ended"
        report["station_after"] = station
    report["close"] = d.close()
    catalog = json.loads((state(work) / "catalog.json").read_text(encoding="utf-8"))
    report["exports"] = [{k: e[k] for k in ("path", "version", "bytes", "sha256", "created")} |
                         {"hdr": e["settings"]["hdr"], "color_space": e["settings"]["color_space"]}
                         for e in catalog.get("photo_exports", [])]
    report["versions"] = [{k: v.get(k) for k in ("id", "name", "created")} for v in catalog.get("photo_versions", [])]
    return report


def main():
    work = Path(sys.argv[1]).resolve()
    for step in sys.argv[2:]:
        if step == "setup":
            result = setup(work)
        elif step == "pair":
            result = batch(work, "pair", True, True)
        elif step == "hdr-only":
            result = batch(work, "hdr-only", True, False)
        elif step == "sdr-only":
            result = batch(work, "sdr-only", False, True)
        elif step == "edit-sdr-only":
            result = batch(work, "edit-sdr-only", False, True, exposure=0.3)
        else:
            raise SystemExit(f"unknown step {step}")
        (work / f"report-{step}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(step, json.dumps(result, indent=1)[:3000], flush=True)


if __name__ == "__main__":
    main()
