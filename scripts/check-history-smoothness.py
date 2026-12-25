#!/usr/bin/env python3
"""Is Develop as smooth with the history file as without it (rule 51)?

One saved render, copied by check-smoothness.py for every launch. The arms are
the same build with STREHL_EDIT_HISTORY=on and without it, in turns, and each
arm runs with a history of --steps steps beside the photograph: the arm without
the setting must not see it. Run it on an idle PC only, on a typical photograph,
then with --steps 5000, which is where a long history would show.

  python scripts/check-history-smoothness.py --exe Strehl.exe --history-program strehl-history.exe \\
      --run RUN --catalog projects.json --out FRESH [--pairs 5] [--steps 200] [--window]

It moves the photograph (zoom and pan) in Develop. It does not drag a slider: the
input script has no such target in Develop yet, so that is looked at by hand.
RUN is only read; the history is made in a copy. Exit 0: no regression in the
median pair; 1: a regression; 2: a launch failed.
"""
import argparse
import json
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = {"schema": 1, "settle_ms": 600, "phases": [
    {"name": "zoom", "kind": "zoom", "steps": 24, "out_steps": 8, "notch": 60, "interval_ms": 40},
    {"name": "pan", "kind": "pan", "steps": 240, "radius": 0.2, "interval_ms": 8}]}


def a_copy(run, catalog, out):
    """The render without its RAWs, and a catalog that names only the copy."""
    record = next(r for r in json.loads(catalog.read_text(encoding="utf-8"))["runs"]
                  if Path(r["directory"]).resolve() == run)
    copy = out / "run"
    copy.mkdir()
    photo = Path(record["output"]).resolve()
    for path in [photo, Path(record["log"]).resolve(), run / "master.tiff", run / "confidence.tiff",
                 *photo.parent.glob(photo.stem + ".strehl-*.json")]:
        if path.is_file():
            there = copy / path.relative_to(run)
            there.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, there)
    text = json.dumps({"layout": {}, "runs": [record], "nodes": [], "selected": None, "next_node_id": 1})
    for old in {record["directory"], str(run)}:
        text = text.replace(json.dumps(old)[1:-1], json.dumps(str(copy))[1:-1])
    (out / "projects.json").write_text(text, encoding="utf-8")
    return copy, out / "projects.json", copy / photo.relative_to(run)


def a_history(program, edits, steps):
    """So many steps by an agent beside the copy, through the one model."""
    def ask(call, **more):
        asked = json.dumps({"call": call, "edits": str(edits), "by": {"kind": "agent", "name": "check"}} | more)
        got = json.loads(subprocess.run([program], input=asked, capture_output=True, text=True,
                                        encoding="utf-8").stdout)
        if "refused" in got:
            raise SystemExit(got["refused"])
        return got

    now = ask("begin")
    for i in range(steps):
        settings = now["settings"]
        settings["global"]["tint"] = 0.1 if i % 2 else 0.2
        end = {"seen": now["last"], "seen_check": now["check"], "from": now["last"], "from_check": now["check"]}
        now = ask("step", settings=settings, **end)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("--exe", "--history-program", "--run", "--catalog", "--out"):
        parser.add_argument(name, required=True, type=Path)
    parser.add_argument("--pairs", type=int, default=5)
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--window", action="store_true")
    parser.add_argument("--list", action="store_true", help="with the Versions tab open, where the steps are listed")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)
    copy, catalog, photo = a_copy(args.run.resolve(strict=True), args.catalog, out)
    program = str(args.history_program.resolve(strict=True))
    a_history(program, photo.with_suffix(".strehl-edits.json"), args.steps)
    script = out / "script.json"
    script.write_text(json.dumps(SCRIPT), encoding="utf-8")
    worst = {}
    for pair in range(args.pairs):
        for arm in (("off", "on") if pair % 2 == 0 else ("on", "off")):
            command = [sys.executable, str(HERE / "check-smoothness.py"), "run", "--exe", str(args.exe),
                       "--run", str(copy), "--catalog", str(catalog), "--route", "develop",
                       "--script", str(script), "--out", str(out / f"{pair}-{arm}")]
            command += ["--window"] if args.window else []
            command += ["--overlay", "develop-steps"] if args.list else []
            command += ["--env", "STREHL_EDIT_HISTORY=on"] if arm == "on" else []
            if subprocess.run(command).returncode:
                return 2
        found = [json.loads((out / f"{pair}-{arm}" / "result.json").read_text(encoding="utf-8"))
                 ["summary"]["phases"] for arm in ("off", "on")]
        for off, on in zip(*found):
            for what in ("latency", "frame_time"):
                worst.setdefault((off["name"], what), []).append(on[what]["p95"] - off[what]["p95"])
    failed = False
    for (phase, what), more in worst.items():
        middle = statistics.median(more)
        failed |= middle > 1.0
        print(f"{phase} {what} p95, on minus off: median {middle:+.2f} ms of {[round(m, 2) for m in more]}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
