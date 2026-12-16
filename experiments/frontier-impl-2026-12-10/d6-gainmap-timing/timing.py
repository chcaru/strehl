"""Lane d6-gainmap: the rule 51 timing of the desktop's one-file ("Both in one file") export against today's HDR file
alone. Written for the root to run in a quiet window; the lane has not run it (no timings by the lane).

usage: python -I timing.py EXE WORK [--runs 3] [--dry-run] [--until HH:MM]

Timing lane copy (2026-12-15): adds the sdr arm, full size first, the root's idle probe before each run, a start
deadline and a stop file (WORK/stop); see d6-gainmap-timing.md for the diff. The measurement per run is unchanged.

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
  memory       the desktop's private bytes and working set, sampled every 0.25 s on a thread of this script
               (GetProcessMemoryInfo) from just before the request until the batch ends. For each: the level just
               before the request (`*_before`), the maximum during the batch (`*_max`) and its rise over that level
               (`*_rise`), in bytes, with the sample count. Opening the photograph can set the process's lifetime
               peak, so the batch's own peak is the sampled maximum, not PeakWorkingSet64; that lifetime peak is
               kept too (`peak_ws_lifetime_before/after`) as a cross-check. A peak shorter than 0.25 s can be missed.
  bytes, sha   of the written file
Plus host load before each run (CPU % over 1 s, free memory) and the binary's SHA-256.
A run that stops early (an error, a crash, a timeout) is recorded with `complete: false` and its error, never
dropped; its desktop is stopped by its process id. `summary` lists every cell (photograph, size, arm) with its
complete and incomplete runs; a cell is complete only with all its runs complete.

Each photograph's run folder is copied once from the owner's run (read only) into WORK; the copy's written exports
are deleted after each run. Catalog, presets, LOCALAPPDATA and capture settings are made fresh per run in WORK.
Results: WORK/timing.json (appended per run, so a stopped run keeps the finished cells; a cell is complete only with
all its runs).
"""
import hashlib
import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch as B  # noqa: E402

PHOTOGRAPHS = {
    "harlequin": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0"),
    "moth": Path(r"C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0"),
}
SIZES = {"full": B.FULL_SETTINGS, "web": B.WEB_SETTINGS}  # timing lane: full first, so a short window keeps it
PRESET = "%032x" % 1
# timing lane: a third arm, sdr (the sRGB SDR twin of the same preset, unmarked), in a Latin square per photograph
# and size, so each arm takes each position once over three runs.
ORDERS = (("both", "hdr", "sdr"), ("hdr", "sdr", "both"), ("sdr", "both", "hdr"))
IDLE = r"C:\strehl-scratch\impl\root\idle.ps1"


def idle_line():
    """timing lane: the root's idle probe; stop when the owner is back (idle_s < 300) or a game runs (wow=1)."""
    line = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", IDLE],
                          capture_output=True, text=True).stdout.strip()
    fields = dict(f.split("=", 1) for f in line.split() if "=" in f)
    try:
        ok = float(fields["idle_s"].replace(",", "")) >= 300 and fields["wow"] == "0"
    except (KeyError, ValueError):
        ok = False
    return line, ok


def host_load():
    ps = ("$c=(Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 1 -MaxSamples 1)"
          ".CounterSamples[0].CookedValue; $m=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory;"
          " Write-Output ('{0:N1} {1}' -f $c, $m)")
    out = subprocess.run(["pwsh", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.split()
    return {"cpu_percent": float(out[0].replace(",", "")), "free_memory_gb": round(int(out[1]) / 1048576, 1)} \
        if len(out) == 2 else {"raw": out}


class Memory:
    """Private bytes and working set of one process, sampled every `every` seconds on a thread."""

    def __init__(self, pid, every=0.25):
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):  # PROCESS_MEMORY_COUNTERS_EX
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                        ("PrivateUsage", ctypes.c_size_t)]

        self.ctypes, self.Counters, self.every = ctypes, Counters, every
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        self.kernel = kernel
        # PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ
        self.handle = kernel.OpenProcess(0x1000 | 0x0010, False, pid)
        if not self.handle:
            raise OSError(f"OpenProcess {pid}: {ctypes.get_last_error()}")
        self.samples, self.stop_flag, self.thread = [], threading.Event(), None

    def read(self):
        c = self.Counters()
        c.cb = self.ctypes.sizeof(c)
        if not self.psapi.GetProcessMemoryInfo(self.handle, self.ctypes.byref(c), c.cb):
            return None
        return {"private": c.PrivateUsage, "ws": c.WorkingSetSize, "peak_ws": c.PeakWorkingSetSize}

    def start(self):
        self.before = self.read()

        def loop():
            while not self.stop_flag.is_set():
                sample = self.read()
                if sample:
                    self.samples.append(sample)
                self.stop_flag.wait(self.every)

        self.thread = threading.Thread(target=loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_flag.set()
        if self.thread:
            self.thread.join()
        after = self.read()
        if after:
            self.samples.append(after)
        self.kernel.CloseHandle(self.handle)
        out = {"samples": len(self.samples), "peak_ws_lifetime_before": self.before and self.before["peak_ws"],
               "peak_ws_lifetime_after": after and after["peak_ws"]}
        for key in ("private", "ws"):
            level = self.before[key] if self.before else None
            top = max((s[key] for s in self.samples), default=None)
            out[f"{key}_before"], out[f"{key}_max"] = level, top
            out[f"{key}_rise"] = top - level if top is not None and level is not None else None
        return out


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
    settings = B.sdr(SIZES[size]) if arm == "sdr" else SIZES[size]  # timing lane: the sRGB SDR twin, unmarked
    presets = {"version": 1, "template": "{subject}-{view}-{preset}",
               "presets": [B.preset(PRESET, f"{size}-{arm}", settings)]}
    (work / "export-presets.json").write_text(json.dumps(presets), encoding="utf-8")
    if arm == "both":
        (work / "export-presets.gain-map.json").write_text(json.dumps({"format": 1, "ids": [PRESET]}),
                                                           encoding="utf-8")


def one(exe, work, run, size, arm, label, deadline_s=3600):
    """One run; never raises. An incomplete run carries `complete: false` and its error."""
    result = {"complete": False}
    before = set(run.glob("*.avif"))
    d = memory = None
    try:
        workspace(work, run, size, arm)
        d = B.Desk(exe, work, True, label)
        d.run = run  # timing lane: Desk defaults to WORK/run; open this photograph's copy, as the catalog names
        d.launch()  # a launch that fails after starting the desktop still leaves its pid for the stop below
        result["pid"] = d.pid
        result["load"] = host_load()
        memory = Memory(d.pid)
        memory.start()
        started = time.time()
        code, out, err = d.ctl("export-ticked", timeout=120)
        result["request_exit"] = code
        if code != 0:
            raise RuntimeError(f"export-ticked exit {code}: {out[-300:]} {err[-300:]}")
        while True:
            time.sleep(0.25)
            station = d.snapshot()["export_capabilities"]["station"]
            if not station["running"]:
                break
            if time.time() - started > deadline_s:
                raise TimeoutError(f"the batch ran past {deadline_s} s")
        result["poll_s"] = round(time.time() - started, 2)
        result["memory"], memory = memory.stop(), None
        result["station_result"] = station["result"]
        result["station_error"] = station["error"]
        if station["error"]:
            raise RuntimeError(f"station error: {station['error']}")
        result["close"], d = d.close(), None
        written = sorted(set(run.glob("*.avif")) - before)
        if len(written) != 1:
            raise RuntimeError(f"expected one written file, found {[p.name for p in written]}")
        result["wall_s"] = round(written[0].stat().st_mtime - started, 2)
        result["bytes"] = written[0].stat().st_size
        result["sha"] = hashlib.sha256(written[0].read_bytes()).hexdigest()
        result["complete"] = True
    except Exception as error:  # a run that stops early is reported, not dropped
        result["error"] = f"{type(error).__name__}: {error}"[:600]
    finally:
        if memory is not None:
            result["memory_partial"] = memory.stop()
        if d is not None and getattr(d, "pid", None):
            result["close"] = d.close()
        for path in set(run.glob("*.avif")) - before:
            path.unlink()
    return result


def summary(cells, plan):
    """Every planned cell with its complete and incomplete runs; complete only with all its runs complete."""
    out = []
    for key in dict.fromkeys((p, s, a) for p, s, a, _ in plan):
        planned = sorted(n for p, s, a, n in plan if (p, s, a) == key)
        runs = [c for c in cells if (c["photograph"], c["size"], c["arm"]) == key]
        done = sorted(c["run"] for c in runs if c.get("complete"))
        out.append({"photograph": key[0], "size": key[1], "arm": key[2], "planned": planned, "complete_runs": done,
                    "incomplete_runs": sorted(c["run"] for c in runs if not c.get("complete")),
                    "not_run": [n for n in planned if n not in {c["run"] for c in runs}],
                    "complete": done == planned})
    return out


def main():
    exe, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 3
    dry = "--dry-run" in sys.argv
    work.mkdir(parents=True, exist_ok=True)
    log = work / "timing.json"
    until = sys.argv[sys.argv.index("--until") + 1] if "--until" in sys.argv else None  # HH:MM, no run starts after
    plan = []
    for size in SIZES:
        for photo in PHOTOGRAPHS:
            for n in range(runs):
                plan += [(photo, size, arm, n + 1) for arm in ORDERS[n % 3]]
    header = {"exe": str(exe), "exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(), "runs": runs,
              "plan": plan, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    if dry:
        print(json.dumps(header, indent=1))
        return
    records = json.loads(log.read_text(encoding="utf-8")) if log.exists() else {"header": header, "cells": []}
    records["header"]["until"] = until
    records.setdefault("stops", [])
    for photo, size, arm, n in plan:
        line, ok = idle_line()
        why = None if ok else f"idle probe: {line}"
        if why is None and until and time.strftime("%H:%M") >= until:
            why = f"the start deadline {until} passed"
        if why is None and (work / "stop").exists():
            why = "stop file"
        if why:
            records["stops"].append({"before": [photo, size, arm, n], "why": why, "idle": line,
                                     "time": time.strftime("%H:%M:%S")})
            records["summary"] = summary(records["cells"], plan)
            log.write_text(json.dumps(records, indent=1), encoding="utf-8")
            print(json.dumps({"stopped": why}))
            return
        run = work / f"run-{photo}"
        if not run.exists():
            run.mkdir()
            for name in B.COPY:
                shutil.copyfile(PHOTOGRAPHS[photo] / name, run / name)
        label = f"{photo}-{size}-{arm}-{n}-{int(time.time())}"
        cell = {"photograph": photo, "size": size, "arm": arm, "run": n, "idle": line,
                **one(exe, work, run, size, arm, label)}
        records["cells"].append(cell)
        records["summary"] = summary(records["cells"], plan)
        log.write_text(json.dumps(records, indent=1), encoding="utf-8")
        memory = cell.get("memory") or {}
        print(json.dumps({**{k: cell.get(k) for k in ("photograph", "size", "arm", "run", "complete", "wall_s",
                                                      "bytes", "error")},
                          **{k: memory.get(k) for k in ("private_max", "private_rise", "ws_max", "ws_rise")}}))


if __name__ == "__main__":
    main()
