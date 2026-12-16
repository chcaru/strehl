"""Candidate 15 (integration; desk14.py with the owner's three image presets and a Relief file): one export
batch from a desktop build, headless and in scratch.

  python -I desk15.py EXE WORK RUN WORDS [RELIEF=<value>|RELIEF=none] [NAME=VALUE ...]

RELIEF=<value> writes {"format": 1, "relief": <value>} as WORK\\run\\result.strehl-relief.json before the launch;
its bytes after the session are reported.

EXE: a Strehl desktop executable. WORK: a fresh folder. RUN: a folder holding master.tiff, result.tiff,
render.log and result.strehl-edits.json; the TIFFs and log are copied into WORK\\run (not linked).
WORDS: `plain` (Artist and Copyright short ASCII, no description) or `long` (Artist, Copyright and a
description at their length limits, non-ASCII, with a newline in the description). NAME=VALUE pairs are
set in the desktop's environment; every other STREHL_* variable is removed.

Scratch everything: LOCALAPPDATA (WORK\\state), catalog, presets, studio.json, a capture settings file
that points at a dead address. The desktop is driven only through scripts/strehl-control.py: launch with
--open-run, export-ticked once, snapshot until the batch ends, shutdown. Writes WORK\\report.json.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path(r"C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py")


def preset(n, name, settings, words):
    return {"id": "%032x" % n, "name": name, "enabled": True,
            "output": {"kind": "image", "settings": settings, "copyright": words, "description": words}}


def avif(space, hdr, quality, speed, resize=None, sharpen=False):
    s = {"format": "avif", "color_space": space, "hdr": hdr, "quality": quality, "speed": speed}
    if resize:
        s["resize"] = {"long_edge": resize, "filter": "lanczos3" if hdr else "mitchell"}
    if sharpen:
        s["sharpen"] = {"amount": 0.6, "radius_px": 0.9, "threshold": 0.02}
    return s


# One HDR and one SDR preset as the site would take them, plus the other ranges, spaces and sizes.
PRESETS = [
    preset(1, "HDR", avif("rec2020", True, 90, 8), True),
    preset(2, "SDR", avif("srgb", False, 90, 8), True),
    preset(3, "P3HDR", avif("display_p3", True, 80, 9), False),
    preset(4, "P3", avif("display_p3", False, 80, 9), True),
    preset(5, "R2020SDR", avif("rec2020", False, 80, 9, resize=3000), True),
    preset(6, "WebSDR", avif("srgb", False, 72, 9, resize=1600, sharpen=True), True),
    preset(7, "WebHDR", avif("rec2020", True, 72, 9, resize=1200, sharpen=True), False),
    preset(8, "Tiny", avif("srgb", False, 60, 10, resize=24), True),
    preset(9, "JPEG", {"format": "jpeg", "color_space": "srgb", "hdr": False, "quality": 90, "speed": 6,
                       "resize": {"long_edge": 2000, "filter": "mitchell"}}, True),
    preset(10, "PNG", {"format": "png", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 6,
                       "resize": {"long_edge": 1000, "filter": "mitchell"}}, True),
    # Integration, candidate 14: a TIFF, and a one-file SDR+HDR preset marked for the gain map (exported as
    # one file only with STREHL_GAIN_MAP=on; otherwise as a plain HDR AVIF).
    preset(11, "TIFF", {"format": "tiff", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 6,
                        "resize": {"long_edge": 1500, "filter": "mitchell"}}, True),
    preset(12, "Both", avif("rec2020", True, 90, 8, resize=2546), True),
    # Candidate 15: the owner's three image presets as his export-presets.json holds them (read only), Print
    # (TIFF Display P3, full size) ticked here.
]
OWNER = json.loads(Path(r"C:\Users\chris\AppData\Local\Strehl\export-presets.json").read_text(encoding="utf-8"))
for n, p in enumerate([p for p in OWNER["presets"] if p["output"]["kind"] == "image"], start=13):
    PRESETS.append({"id": "%032x" % n, "name": "Owner" + p["name"], "enabled": True, "output": p["output"]})

WORDS = {
    "plain": ({"artist": "Review Avif", "copyright": "(c) 2026 Review Avif"}, None),
    # Artist 256 UTF-8 bytes, Copyright 512, description 2048 with a newline; non-ASCII throughout.
    "long": ({"artist": ("Zoë Ångström 東京 " * 40).encode()[:256].decode("utf-8", "ignore").strip(),
              "copyright": ("© 2026 Ünïcödé — ‘quoted’ “text” µm ® " * 40).encode()[:512]
              .decode("utf-8", "ignore").strip()},
             ("Weevil, 甲虫 — scales ‘glinting’\nsecond line µm " * 80).encode()[:2048]
             .decode("utf-8", "ignore").strip()),
}


def env_for(work, extra):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("STREHL_")}
    env.update(extra)
    env["LOCALAPPDATA"] = str(work / "state")
    env["XDG_STATE_HOME"] = str(work / "state")
    return env


def ctl(exe, work, extra, *args, timeout=60):
    command = [sys.executable, "-I", str(HELPER), "--exe", str(exe), "--session-file",
               str(work / "session" / "ready.json"), "--timeout", str(min(timeout, 300)), *args]
    done = subprocess.run(command, capture_output=True, text=True, env=env_for(work, extra),
                          timeout=timeout + 120)
    return done.returncode, done.stdout, done.stderr


def main():
    exe, work, run = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    words = sys.argv[4]
    extra = dict(a.split("=", 1) for a in sys.argv[5:])
    relief = extra.pop("RELIEF", "none")
    assert all(k.startswith("STREHL_") for k in extra)
    work.mkdir()
    (work / "session").mkdir()
    (work / "run").mkdir()
    (work / "out").mkdir()
    for name in ("master.tiff", "result.tiff", "render.log", "result.strehl-edits.json"):
        shutil.copyfile(run / name, work / "run" / name)
    relief_file = work / "run" / "result.strehl-relief.json"
    if relief != "none":
        relief_file.write_text(json.dumps({"format": 1, "relief": float(relief)}), encoding="utf-8")
    relief_before = relief_file.read_bytes() if relief_file.exists() else None
    edits_before = (work / "run" / "result.strehl-edits.json").read_bytes()
    state = work / "state" / "Strehl"
    state.mkdir(parents=True)
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    studio, description = WORDS[words]
    record = {"directory": str(work / "run"), "source": str(work / "run"),
              "output": str(work / "run" / "result.tiff"), "log": str(work / "run" / "render.log"),
              "label": "white scarab (review avif-exif copy)", "created": 1794242079, "status": "Saved",
              "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None, "workers": 1}
    catalog = {"layout": {}, "runs": [record], "nodes": [], "selected": None, "next_node_id": 1}
    if description:
        catalog["photo_descriptions"] = {str(work / "run" / "result.tiff"): description}
    (state / "catalog.json").write_text(json.dumps(catalog, indent=1), encoding="utf-8")
    (state / "studio.json").write_text(json.dumps(studio), encoding="utf-8")
    (state / "export-presets.json").write_text(json.dumps(
        {"version": 1, "template": "{subject}-{view}-{preset}", "presets": PRESETS}, indent=1),
        encoding="utf-8")
    (state / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": ["%032x" % 12]}),
                                                         encoding="utf-8")
    report = {"exe": str(exe), "env": extra, "words": words, "studio": studio, "description": description,
              "relief": relief}
    code, out, err = ctl(exe, work, extra, "launch", "--open-run", str(work / "run"), "--catalog",
                         str(state / "catalog.json"), "--output-dir", str(work / "out"),
                         "--capture-settings", str(work / "capture.json"), timeout=180)
    assert code == 0, (code, out[-500:], err[-500:])
    pid = json.loads(out)["data"]["pid"]
    report["pid"] = pid
    try:
        deadline = time.monotonic() + 600
        while True:
            code, out, err = ctl(exe, work, extra, "snapshot")
            assert code == 0, (code, err[-300:])
            result = json.loads(out)["data"]["result"]
            if result.get("photo_ready") and result["export_capabilities"]["station"]["loaded"]:
                break
            assert time.monotonic() < deadline, "photograph or presets never ready"
            time.sleep(2.0)
        report["build"] = result.get("build") or result.get("build_id")
        report["relief_seen"] = [result.get("relief"), result.get("relief_held")]
        report["ticked"] = result["export_capabilities"]["station"].get("ticked")
        code, out, err = ctl(exe, work, extra, "export-ticked", timeout=120)
        report["export_ticked"] = {"exit": code, "reply": out[-600:], "stderr": err[-300:]}
        assert code == 0, report["export_ticked"]
        deadline = time.monotonic() + 3600
        while True:
            time.sleep(5.0)
            code, out, err = ctl(exe, work, extra, "snapshot")
            station = json.loads(out)["data"]["result"]["export_capabilities"]["station"]
            if not station["running"]:
                break
            assert time.monotonic() < deadline, "the batch never ended"
        report["station_after"] = station
    finally:
        time.sleep(2.0)
        code, out, err = ctl(exe, work, extra, "shutdown", timeout=60)
        report["shutdown_exit"] = code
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
    report["relief_file_after"] = (relief_file.read_bytes().decode("latin1") if relief_file.exists() else None)
    report["relief_file_unchanged"] = (relief_file.read_bytes() if relief_file.exists() else None) == relief_before
    report["edits_unchanged"] = (work / "run" / "result.strehl-edits.json").read_bytes() == edits_before
    cat = json.loads((state / "catalog.json").read_text(encoding="utf-8"))
    report["exports"] = [{k: e.get(k) for k in ("path", "version", "bytes", "sha256", "created")}
                         for e in cat.get("photo_exports", [])]
    (work / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("exe", "env", "words", "relief", "relief_seen", "relief_file_unchanged",
                                                 "edits_unchanged", "shutdown_exit", "exited")}))
    for e in report["exports"]:
        print(e["path"], e["bytes"])


if __name__ == "__main__":
    main()
