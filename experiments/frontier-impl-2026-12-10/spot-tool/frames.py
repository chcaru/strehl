"""Develop frame times, base and this build, with 0, 8 and 50 ground spots (lane spot-tool).

usage: python -I frames.py OUT_DIR

Each arm is one scripts/check-smoothness.py run (offscreen, Develop, zoom then pan on the photograph, the
script develop-script.json) on runs/a with that arm's sidecar, under the GPU lock. Arms run in the order
listed and then reversed. The copied fixture (master included) is deleted after each run; result.json stays.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import desk  # noqa: E402

SMOOTH = Path(r"C:\strehl-scratch\impl\wt\spot-tool\scripts\check-smoothness.py")
LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")
RUN = HERE / "runs" / "a"
ARMS = [
    ("B0", "bin/strehl-ui-base.exe", "sidecar-a-owner.json", False),
    ("M0", "bin/strehl-ui-mine3.exe", "sidecar-a-owner.json", False),
    ("M0t", "bin/strehl-ui-mine3.exe", "sidecar-a-owner.json", True),
    ("M8t", "bin/strehl-ui-mine3.exe", "sidecar-a-8.json", True),
    ("M50t", "bin/strehl-ui-mine3.exe", "sidecar-a-50.json", True),
]


def load():
    out = subprocess.run(["pwsh", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average"],
                         capture_output=True, text=True).stdout
    return out.strip()


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True)
    catalog = out / "catalog.json"
    desk.make_catalog(RUN, catalog)
    order = ARMS + ARMS[::-1]
    for n, (name, exe, sidecar, tool) in enumerate(order):
        shutil.copyfile(HERE / sidecar, RUN / "result.strehl-edits.json")
        target = out / f"{n:02d}-{name}"
        command = [sys.executable, "-I", str(SMOOTH), "run", "--exe", str(HERE / exe), "--run", str(RUN),
                   "--catalog", str(catalog), "--route", "develop", "--script", str(HERE / "develop-script.json"),
                   "--out", str(target)]
        if tool:
            command.append("--clear-to-ground")
        while True:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                print("gpu lock held; waiting", flush=True)
                time.sleep(30)
        try:
            (LOCK / "owner.txt").write_text(f"spot-tool {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
            before = load()
            done = subprocess.run(command, capture_output=True, text=True)
            after = load()
        finally:
            (LOCK / "owner.txt").unlink(missing_ok=True)
            LOCK.rmdir()
        print(n, name, "exit", done.returncode, "cpu load % before/after:", before, "/", after, flush=True)
        if done.returncode != 0:
            print(done.stdout[-1500:], done.stderr[-1500:])
        fixture = target / "fixture"
        if fixture.exists():
            shutil.rmtree(fixture)
        result = target / "result.json"
        if result.exists():
            summary = json.loads(result.read_text(encoding="utf-8")).get("summary", {})
            for phase in summary.get("phases", []):
                ft, lat = phase.get("frame_time", {}), phase.get("latency", {})
                print(f"   {phase.get('name')}: valid {phase.get('valid')} frame_time p50 {ft.get("p50_ms")} "
                      f"p95 {ft.get("p95_ms")} p99 {ft.get("p99_ms")} max {ft.get("max_ms")}; "
                      f"latency p50 {lat.get("p50_ms")} p95 {lat.get("p95_ms")}", flush=True)
    shutil.copyfile(HERE / "sidecar-a-owner.json", RUN / "result.strehl-edits.json")


if __name__ == "__main__":
    main()
