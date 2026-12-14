"""Review of lane spot-tool: Develop frame times, base (packaged candidate 7) against the lane's build, with
0, 8 and 50 ground spots, plus repeated base and no-spot runs for A/A comparisons of the gate.

usage: python -I frames.py OUT_DIR

Each arm is one check-smoothness run (through smooth.py: a scratch --capture-settings), offscreen, Develop,
the lane's zoom-then-pan script, on the scratch copy of run h with that arm's sidecar, under the GPU lock.
Arms run in the order listed, then reversed, then four more (B0, M0, B0, M0) for A/A pairs. The copied
fixture is deleted after each run; result.json stays.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANE = HERE.parent.parent / "spot-tool"
SCRATCH = Path(r"C:\strehl-scratch\impl\review-spot")
LOCK = Path(r"C:\strehl-scratch\impl\locks\gpu.lock")
QUIET = Path(r"C:\strehl-scratch\impl\locks\quiet.flag")
RUN = SCRATCH / "runs" / "h"
BASE = SCRATCH / "base" / "Strehl.exe"
MINE = SCRATCH / "bin" / "strehl-ui-mine.exe"
ARMS = [
    ("B0", BASE, "sidecar-h-0.json", False),
    ("M0", MINE, "sidecar-h-0.json", False),
    ("M0t", MINE, "sidecar-h-0.json", True),
    ("M8t", MINE, "sidecar-h-8.json", True),
    ("M50t", MINE, "sidecar-h-50.json", True),
]


def load():
    out = subprocess.run(["pwsh", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average"],
                         capture_output=True, text=True).stdout
    return out.strip()


def main():
    sys.path.insert(0, str(HERE))
    import desk  # noqa: E402
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True)
    catalog = out / "catalog.json"
    desk.make_catalog(RUN, catalog)
    settings = out / "capture.json"
    settings.write_text(json.dumps({"controller": "http://127.0.0.1:9", "pairing_key": "0" * 48,
                                    "lan": "127.0.0.0/8", "receiver_config": str(out / "receiver.json")}),
                        encoding="utf-8")
    by = {a[0]: a for a in ARMS}
    order = ARMS + ARMS[::-1] + [by["B0"], by["M0"], by["B0"], by["M0"]]
    for n, (name, exe, sidecar, tool) in enumerate(order):
        while QUIET.exists():
            time.sleep(30)
        shutil.copyfile(SCRATCH / sidecar, RUN / "result.strehl-edits.json")
        target = out / f"{n:02d}-{name}"
        command = [sys.executable, "-I", str(HERE / "smooth.py"), str(settings), "run", "--exe", str(exe),
                   "--run", str(RUN), "--catalog", str(catalog), "--route", "develop", "--script",
                   str(LANE / "develop-script.json"), "--out", str(target)]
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
            (LOCK / "owner.txt").write_text(f"review-spot {time.strftime('%Y-%m-%d %H:%M:%S')}", encoding="utf-8")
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
                print(f"   {phase.get('name')}: valid {phase.get('valid')} frame_time p50 {ft.get('p50_ms')} "
                      f"p95 {ft.get('p95_ms')} p99 {ft.get('p99_ms')} max {ft.get('max_ms')}; "
                      f"latency p50 {lat.get('p50_ms')} p95 {lat.get('p95_ms')}", flush=True)
    shutil.copyfile(SCRATCH / "sidecar-h-6spots.json", RUN / "result.strehl-edits.json")


if __name__ == "__main__":
    main()
