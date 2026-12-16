"""End-to-end check (avif-exif and site/sdr-from-strehl-export): one photograph exported by a desktop
build with an `HDR` and an `SDR` preset ticked, in one batch, headless and in scratch.

  python -I desk.py EXE WORK RUN

EXE: a packaged Strehl.exe. WORK: a fresh folder. RUN: a scratch render folder holding master.tiff,
result.tiff, render.log and optionally result.strehl-edits.json; they are copied into WORK\\run.

The desktop's LOCALAPPDATA is WORK\\state and its catalog WORK\\state\\Strehl\\catalog.json (headless
refuses the name projects.json). After the batch the catalog is copied to projects.json beside it, the
place the site build reads Strehl's history from, so a build run with LOCALAPPDATA=WORK\\state reads
this scratch history and never the owner's. Presets (written to
the scratch state before launch; the control interface has no command to add one):
  HDR: AVIF, Rec.2020, HDR, quality 100, speed 6, full size, no sharpening, no scale bar, words on.
  SDR: AVIF, sRGB, SDR, quality 100, speed 6, the same size, sharpening and scale bar, words on.
Capture settings point at a dead address. Driven only through scripts/strehl-control.py: launch with
--open-run, export-ticked once, snapshot until the batch ends, shutdown. Writes WORK\\report.json.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(__file__).resolve().parents[5] / "scripts" / "strehl-control.py"


def preset(n, name, settings):
    return {"id": "%032x" % n, "name": name, "enabled": True,
            "output": {"kind": "image", "settings": settings, "copyright": True, "description": False}}


PRESETS = [
    preset(1, "HDR", {"format": "avif", "color_space": "rec2020", "hdr": True, "quality": 100, "speed": 6}),
    preset(2, "SDR", {"format": "avif", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 6}),
]


def main():
    exe, work, run = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    assert str(work).lower().startswith("c:\\strehl-scratch\\impl\\e2e-site\\"), work
    work.mkdir()
    for d in ("session", "run", "out"):
        (work / d).mkdir()
    for name in ("master.tiff", "result.tiff", "render.log", "result.strehl-edits.json"):
        if (run / name).exists() or name != "result.strehl-edits.json":
            shutil.copyfile(run / name, work / "run" / name)
    state = work / "state" / "Strehl"
    state.mkdir(parents=True)
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    record = {"directory": str(work / "run"), "source": str(work / "run"),
              "output": str(work / "run" / "result.tiff"), "log": str(work / "run" / "render.log"),
              "label": "white scarab (e2e copy)", "created": 1794242079, "status": "Saved",
              "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None, "workers": 1}
    catalog = state / "catalog.json"
    catalog.write_text(json.dumps({"layout": {}, "runs": [record], "nodes": [], "selected": None,
                                   "next_node_id": 1}, indent=1), encoding="utf-8")
    (state / "studio.json").write_text(json.dumps({"artist": "E2E Check", "copyright": "(c) 2026 E2E Check"}),
                                       encoding="utf-8")
    (state / "export-presets.json").write_text(json.dumps(
        {"version": 1, "template": "{subject}-{view}-{preset}", "presets": PRESETS}, indent=1), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("STREHL_")}
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")

    def ctl(*args, timeout=60):
        command = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file",
                   str(work / "session" / "ready.json"), "--timeout", str(min(timeout, 300)), *args]
        done = subprocess.run(command, capture_output=True, text=True, env=env, timeout=timeout + 120)
        return done.returncode, done.stdout, done.stderr

    report = {"exe": str(exe)}
    code, out, err = ctl("launch", "--open-run", str(work / "run"), "--catalog", str(catalog),
                         "--output-dir", str(work / "out"), "--capture-settings", str(work / "capture.json"),
                         timeout=180)
    assert code == 0, (code, out[-500:], err[-500:])
    pid = json.loads(out)["data"]["pid"]
    report["pid"] = pid
    try:
        deadline = time.monotonic() + 600
        while True:
            code, out, err = ctl("snapshot")
            assert code == 0, (code, err[-300:])
            result = json.loads(out)["data"]["result"]
            assert not result.get("error"), result.get("error")
            if result.get("photo_ready") and result["export_capabilities"]["station"]["loaded"]:
                break
            assert time.monotonic() < deadline, "photograph or presets never ready"
            time.sleep(2.0)
        report["build"] = result.get("build") or result.get("build_id")
        report["ticked"] = result["export_capabilities"]["station"].get("ticked")
        code, out, err = ctl("export-ticked", timeout=120)
        report["export_ticked"] = {"exit": code, "reply": out[-600:], "stderr": err[-300:]}
        assert code == 0, report["export_ticked"]
        deadline = time.monotonic() + 3600
        while True:
            time.sleep(5.0)
            code, out, err = ctl("snapshot")
            station = json.loads(out)["data"]["result"]["export_capabilities"]["station"]
            if not station["running"]:
                break
            assert time.monotonic() < deadline, "the batch never ended"
        report["station_after"] = station
    finally:
        time.sleep(2.0)
        code, out, err = ctl("shutdown", timeout=60)
        report["shutdown"] = [code, out[-200:]]
        for _ in range(120):
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                   text=True).stdout
            if str(pid) not in alive:
                report["exited"] = True
                break
            time.sleep(1.0)
        else:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            report["exited"] = "stopped by its pid"
    # Headless refuses a catalog named projects.json (the interactive one), so the history the site
    # build reads is a copy of this scratch catalog, put where the interactive desktop keeps its own.
    shutil.copyfile(catalog, state / "projects.json")
    cat = json.loads(catalog.read_text(encoding="utf-8"))
    report["exports"] = [{k: e.get(k) for k in ("path", "version", "bytes", "sha256", "settings")}
                         for e in cat.get("photo_exports", [])]
    (work / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("exe", "build", "shutdown", "exited")}))
    for e in report["exports"]:
        print(e["path"], e["bytes"], e["version"])


if __name__ == "__main__":
    main()
