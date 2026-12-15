"""Lane avif-exif: one batch of real exports from a desktop build, headless, in scratch.

  python -I desk.py EXE WORK RUN [NAME=VALUE ...]

EXE is a packaged Strehl.exe (candidate 13's, or the lane's build). WORK is a fresh folder. RUN is a
scratch run folder holding master.tiff, result.tiff and result.strehl-edits.json (a copy of the white
scarab's run from the review of site-sdr); its two TIFFs are hard-linked into WORK\\run, its edits copied.
NAME=VALUE pairs are set in the desktop's environment (STREHL_GAIN_MAP=on, STREHL_AVIF_EXIF=off); every
other STREHL_* variable is removed.

The desktop gets a scratch LOCALAPPDATA (WORK\\state), a scratch catalog, studio.json with an Artist and a
Copyright, presets (below, all ticked; the gain-map one marked "SDR and HDR in one file"), and a dead-end
capture settings file. Not the installed desktop, its receiver, the owner's settings, presets, library or
store. It presses "Export N files" once (strehl-control.py export-ticked), waits for the batch to end,
shuts the desktop down and writes WORK\\report.json with the catalog's export records.
After the method of the site-sdr review's desk.py.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(__file__).resolve().parents[3] / "scripts" / "strehl-control.py"


def preset(n, name, settings, words):
    return {"id": "%032x" % n, "name": name, "enabled": True,
            "output": {"kind": "image", "settings": settings, "copyright": words, "description": words}}


def avif(space, hdr, quality, speed, resize=None, sharpen=False):
    s = {"format": "avif", "color_space": space, "hdr": hdr, "quality": quality, "speed": speed}
    if resize:
        s["resize"] = {"long_edge": resize, "filter": "mitchell"}
    if sharpen:
        s["sharpen"] = {"amount": 0.5, "radius_px": 0.8, "threshold": 0.016}
    return s


PRESETS = [
    preset(1, "HDR", avif("rec2020", True, 100, 6), True),
    preset(2, "SDR", avif("srgb", False, 100, 6), False),
    preset(3, "P3", avif("display_p3", False, 90, 8), True),
    preset(4, "WebSDR", avif("srgb", False, 72, 8, resize=2560, sharpen=True), True),
    preset(5, "WebHDR", avif("rec2020", True, 80, 8, resize=2048), False),
    preset(6, "GM", avif("rec2020", True, 90, 8), True),
    preset(7, "JPEG", {"format": "jpeg", "color_space": "srgb", "hdr": False, "quality": 90, "speed": 6,
                       "resize": {"long_edge": 2560, "filter": "mitchell"}}, True),
    preset(8, "TIFF", {"format": "tiff", "color_space": "display_p3", "hdr": False, "quality": 100,
                       "speed": 6}, True),
    preset(9, "PNG", {"format": "png", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 6,
                      "resize": {"long_edge": 2048, "filter": "mitchell"}}, False),
]
GAIN_MAP_IDS = ["%032x" % 6]


class Desk:
    def __init__(self, exe, work, extra):
        self.exe, self.work, self.extra = exe, work, extra
        self.session = work / "session"
        self.session.mkdir()

    def env(self):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("STREHL_")}
        env.update(self.extra)
        env["LOCALAPPDATA"] = str(self.work / "state")
        env["XDG_STATE_HOME"] = str(self.work / "state")
        return env

    def ctl(self, *args, timeout=60):
        command = [sys.executable, "-I", str(HELPER), "--exe", str(self.exe), "--session-file",
                   str(self.session / "ready.json"), "--timeout", str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=self.env(), timeout=timeout + 120)
        return done.returncode, done.stdout, done.stderr

    def snapshot(self):
        code, out, err = self.ctl("snapshot")
        assert code == 0, (code, err[-300:])
        self.result = json.loads(out)["data"]["result"]
        return self.result

    def launch(self):
        code, out, err = self.ctl("launch", "--open-run", str(self.work / "run"), "--catalog",
                                  str(self.state / "catalog.json"), "--output-dir", str(self.work / "out"),
                                  "--capture-settings", str(self.work / "capture.json"), timeout=180)
        assert code == 0, (code, out[-500:], err[-500:])
        self.pid = json.loads(out)["data"]["pid"]
        deadline = time.monotonic() + 600
        while not (self.snapshot().get("photo_ready")
                   and self.result["export_capabilities"]["station"]["loaded"]):
            assert time.monotonic() < deadline, "photograph or presets never ready"
            time.sleep(2.0)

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
        return f"shutdown exit {code}; process {self.pid} did not exit, stopped by its pid"

    @property
    def state(self):
        return self.work / "state" / "Strehl"


def main():
    exe, work, run = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    extra = dict(a.split("=", 1) for a in sys.argv[4:])
    assert all(k.startswith("STREHL_") for k in extra)
    work.mkdir()
    (work / "run").mkdir()
    for name in ("master.tiff", "result.tiff", "render.log"):
        os.link(run / name, work / "run" / name)
    shutil.copyfile(run / "result.strehl-edits.json", work / "run" / "result.strehl-edits.json")
    (work / "out").mkdir()
    d = Desk(exe, work, extra)
    d.state.mkdir(parents=True)
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    record = {"directory": str(work / "run"), "source": str(work / "run"),
              "output": str(work / "run" / "result.tiff"), "log": str(work / "run" / "render.log"),
              "label": "white scarab (lane avif-exif copy)", "created": 1794242079, "status": "Saved",
              "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None, "workers": 1}
    (d.state / "catalog.json").write_text(json.dumps(
        {"layout": {}, "runs": [record], "nodes": [], "selected": None, "next_node_id": 1}, indent=2),
        encoding="utf-8")
    (d.state / "studio.json").write_text(json.dumps(
        {"artist": "Lane Avif Exif", "copyright": "© 2026 Lane Avif Exif"}), encoding="utf-8")
    (d.state / "export-presets.json").write_text(json.dumps(
        {"version": 1, "template": "{subject}-{view}-{preset}", "presets": PRESETS}, indent=1),
        encoding="utf-8")
    (d.state / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": GAIN_MAP_IDS}),
                                                          encoding="utf-8")
    report = {"exe": str(exe), "env": extra}
    d.launch()
    report["build"] = d.result.get("build") or d.result.get("build_id")
    station = d.result["export_capabilities"]["station"]
    report["one_file"] = station.get("one_file")
    report["ticked"] = station.get("ticked")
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
    catalog = json.loads((d.state / "catalog.json").read_text(encoding="utf-8"))
    report["exports"] = [{k: e.get(k) for k in ("path", "version", "bytes", "sha256", "created")}
                         for e in catalog.get("photo_exports", [])]
    (work / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1)[:4000])


if __name__ == "__main__":
    main()
