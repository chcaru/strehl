"""Lane d6-gainmap: the rule 51 timing of the desktop's one-file ("Both in one file") export against today's HDR file
alone. Written for the root to run in a quiet window; the lane has not run it (no timings by the lane).

usage: python -I timing.py EXE WORK [--runs 3] [--dry-run]

Arms, each a fresh headless desktop (scripts/strehl-control.py) with one ticked preset, run by `export-ticked`:
  photograph  harlequin (typical) and moth (the largest export of the three: 7.85 MB at Web size today);
              every master here is 9504 x 6336, so "largest" is by coded size, not by pixels
  size        Web (the owner's recorded Web preset: AVIF Rec.2020 HDR, quality 100, speed 0, Mitchell to 2546 px,
              sharpening 0.5 / 0.8 / 0.016) and full (the default HDR preset: quality 100, speed 6, no resize)
  arm         both (the preset marked "Both in one file") and hdr (the same preset unmarked: today's HDR file)
  runs        3 of each, interleaved ABBA (both, hdr, hdr, both, ...) per photograph and size
STREHL_GAIN_MAP=on for every arm (an unmarked preset writes today's HDR file byte for byte; VERIFIED in the lane's
test a_one_file_preset_with_the_switch_off_says_it_wrote_hdr and the reviews). Other STREHL_* variables are stripped.

Per run it records:
  wall_s       from just before the request is sent to the written file's last-modified time (the file is written
               last, by rename); a 0.25 s snapshot poll's end time is kept as a cross-check (poll_s)
  peak_ws_*    the desktop's PeakWorkingSet64 just before the request (after the photograph opened) and after the
               batch; the export's own peak shows only when `after` exceeds `before`
  bytes, sha   of the written file
Plus host load before each run (CPU % over 1 s, free memory) and the binary's SHA-256.

Each photograph's run folder is copied once from the owner's run (read only) into WORK; the copy's written exports
are deleted after each run. Catalog, presets, LOCALAPPDATA and capture settings are made fresh per run in WORK.
Results: WORK/timing.json (appended per run, so a stopped run keeps the finished cells; a cell is complete only with
all its runs).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch as B  # noqa: E402

PHOTOGRAPHS = {
    "harlequin": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0"),
    "moth": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0"),
}
SIZES = {"web": B.WEB_SETTINGS, "full": B.FULL_SETTINGS}
PRESET = "%032x" % 1


def host_load():
    ps = ("$c=(Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 1 -MaxSamples 1)"
          ".CounterSamples[0].CookedValue; $m=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory;"
          " Write-Output ('{0:N1} {1}' -f $c, $m)")
    out = subprocess.run(["pwsh", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.split()
    return {"cpu_percent": float(out[0].replace(",", "")), "free_memory_gb": round(int(out[1]) / 1048576, 1)} \
        if len(out) == 2 else {"raw": out}


def peak(pid):
    ps = f"(Get-Process -Id {pid}).PeakWorkingSet64"
    out = subprocess.run(["pwsh", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
    return int(out) if out.isdigit() else None


def workspace(work, run, size, arm):
    """A fresh workspace beside the photograph's run copy: one ticked preset, marked for one file in the both arm."""
    for name in ("state", "out", "catalog.json", "catalog.gain-map.json", "export-presets.json",
                 "export-presets.gain-map.json", "capture.json"):
        path = work / name
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    for sub in ("state", "out"):
        (work / sub).mkdir()
    (work / "capture.json").write_text(json.dumps({
        "controller": "http://127.0.0.1:9", "pairing_key": "0" * 48, "lan": "127.0.0.0/8",
        "receiver_config": str(work / "receiver.json")}), encoding="utf-8")
    record = {"directory": str(run), "source": str(run), "output": str(run / "result.tiff"),
              "log": str(run / "render.log"), "label": "timing copy", "created": 1795373067, "status": "Saved",
              "frames": 0, "sources": [], "settings": {}, "exposure": None, "gate": None, "workers": 1}
    (work / "catalog.json").write_text(json.dumps({"layout": {}, "runs": [record], "nodes": [], "selected": None,
                                                   "next_node_id": 1}), encoding="utf-8")
    presets = {"version": 1, "template": "{subject}-{view}-{preset}",
               "presets": [B.preset(PRESET, f"{size}-{arm}", SIZES[size])]}
    (work / "export-presets.json").write_text(json.dumps(presets), encoding="utf-8")
    if arm == "both":
        (work / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": [PRESET]}),
                                                           encoding="utf-8")


def one(exe, work, run, size, arm, label):
    workspace(work, run, size, arm)
    before = set(run.glob("*.avif"))
    d = B.Desk(exe, work, True, label).launch()
    result = {"load": host_load(), "peak_ws_before": peak(d.pid)}
    started = time.time()
    code, out, err = d.ctl("export-ticked", timeout=120)
    result["request_exit"] = code
    assert code == 0, (out[-400:], err[-400:])
    while True:
        time.sleep(0.25)
        station = d.snapshot()["export_capabilities"]["station"]
        if not station["running"]:
            break
    result["poll_s"] = round(time.time() - started, 2)
    result["peak_ws_after"] = peak(d.pid)
    result["station_result"] = station["result"]
    result["station_error"] = station["error"]
    result["close"] = d.close()
    written = sorted(set(run.glob("*.avif")) - before)
    assert len(written) == 1, written
    result["wall_s"] = round(written[0].stat().st_mtime - started, 2)
    result["bytes"] = written[0].stat().st_size
    result["sha"] = hashlib.sha256(written[0].read_bytes()).hexdigest()
    written[0].unlink()
    return result


def main():
    exe, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 3
    dry = "--dry-run" in sys.argv
    work.mkdir(parents=True, exist_ok=True)
    log = work / "timing.json"
    plan = []
    for photo in PHOTOGRAPHS:
        for size in SIZES:
            for n in range(runs):
                arms = ("both", "hdr") if n % 2 == 0 else ("hdr", "both")
                plan += [(photo, size, arm, n + 1) for arm in arms]
    header = {"exe": str(exe), "exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(), "runs": runs,
              "plan": plan, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    if dry:
        print(json.dumps(header, indent=1))
        return
    records = json.loads(log.read_text(encoding="utf-8")) if log.exists() else {"header": header, "cells": []}
    for photo, size, arm, n in plan:
        run = work / f"run-{photo}"
        if not run.exists():
            run.mkdir()
            for name in B.COPY:
                shutil.copyfile(PHOTOGRAPHS[photo] / name, run / name)
        label = f"{photo}-{size}-{arm}-{n}-{int(time.time())}"
        cell = {"photograph": photo, "size": size, "arm": arm, "run": n, **one(exe, work, run, size, arm, label)}
        records["cells"].append(cell)
        log.write_text(json.dumps(records, indent=1), encoding="utf-8")
        print(json.dumps({k: cell[k] for k in ("photograph", "size", "arm", "run", "wall_s", "bytes")}))


if __name__ == "__main__":
    main()
