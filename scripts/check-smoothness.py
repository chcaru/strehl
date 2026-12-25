"""U63 smoothness harness: input-to-frame-out times for a scripted scrub, zoom and pan.

The desktop plays a deterministic script into its own egui input once the
workspace is ready (`--input-script`), records every frame's stage times
(`--frame-trace`), then takes the usual screenshot and exits. This script
prepares an isolated copy of a saved render, runs one traced launch, prints
per-phase percentiles and writes a JSON result. `compare` is the gate.

  python scripts/check-smoothness.py run --exe EXE --run SAVED_RUN --catalog CATALOG --out NEW_DIR
  python scripts/check-smoothness.py run --exe EXE --capture-fixture flight --out NEW_DIR --script S.json
  python scripts/check-smoothness.py run ... --env STREHL_DITHER=tpdf   (an arm's switch)
  python scripts/check-smoothness.py summarize TRACE.json
  python scripts/check-smoothness.py compare BASE.json NEW.json [--rel-tol 0.10] [--abs-tol-ms 1.0]

`run` is offscreen by default (no OS window: the workspace is painted into a GPU
texture through strehl-control.py's screenshot path). There, "frame out" is the
GPU finishing the frame's submission. `--window` opens a real native window and
"frame out" is the swapchain's present() returning, with DXGI's reported vblank
(`scanout`) where Windows gives it. Neither covers the OS input path before an
event exists, the compositor and monitor after scanout, or detail tiles that
arrive in later frames. Timings mean something only on an idle PC.

Exit status: run 0 when the trace is complete and every phase hit its target;
compare 0 = no regression, 1 = a p95/p99 regression beyond tolerance,
2 = the two results are not comparable (different mode, script or invalid phase).
"""

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
CONTROL = HERE / "strehl-control.py"
DELAY_ENV = "STREHL_FRAME_TRACE_DELAY_MS"
FRAME_60 = 1000.0 / 60.0
FRAME_30 = 1000.0 / 30.0
GATED = ("latency", "frame_time", "interval")
STAGES = ("wait", "poll", "update", "tessellate", "upload", "acquire", "submit",
          "present", "gpu", "scanout")

# Hover the depth rail across and back, wheel-zoom the photograph in and part
# way out, then drag it round a loop while zoomed. Input at 125 Hz (8 ms) for
# pointer moves, wheel notches 40 ms apart.
DEFAULT_SCRIPT = {
    "schema": 1,
    "settle_ms": 600,
    "phases": [
        {"name": "scrub", "kind": "scrub", "steps": 240, "passes": 2, "interval_ms": 8},
        {"name": "zoom", "kind": "zoom", "steps": 24, "out_steps": 8, "notch": 60,
         "interval_ms": 40},
        {"name": "pan", "kind": "pan", "steps": 240, "radius": 0.2, "interval_ms": 8},
    ],
}

# Capture's plane view: drag along the plane strip (it scrubs by dragging, not
# hovering), then the same zoom and pan on the plane picture.
CAPTURE_SCRIPT = copy.deepcopy(DEFAULT_SCRIPT)
CAPTURE_SCRIPT["phases"][0]["press"] = True


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def percentile(sorted_values, q):
    """Nearest rank: the smallest value with at least q of the sample at or below it."""
    if not sorted_values:
        return None
    rank = max(1, math.ceil(q * len(sorted_values)))
    return sorted_values[rank - 1]


def stats(values):
    values = sorted(v for v in values if v is not None and math.isfinite(v))
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "p50_ms": round(percentile(values, 0.50), 3),
        "p95_ms": round(percentile(values, 0.95), 3),
        "p99_ms": round(percentile(values, 0.99), 3),
        "max_ms": round(values[-1], 3),
        "over_16_7ms": sum(v > FRAME_60 for v in values),
        "over_33ms": sum(v > FRAME_30 for v in values),
    }


def difference(later, earlier):
    if later is None or earlier is None:
        return None
    return later - earlier


def stages_of(record, out_key):
    """Each stage's duration in ms (None where the mode has no such stage)."""
    begin, update_end = record["begin_ms"], record.get("update_end_ms")
    update = difference(update_end, begin)
    if update is not None:
        update -= record.get("poll_ms") or 0.0
    before_submit = record.get("acquired_ms")
    if before_submit is None:
        before_submit = record.get("uploaded_ms")
    return {
        "wait": difference(begin, record.get("input_ms")),
        "poll": record.get("poll_ms"),
        "update": update,
        "tessellate": difference(record.get("paint_start_ms"), update_end),
        "upload": difference(record.get("uploaded_ms"), record.get("paint_start_ms")),
        "acquire": difference(record.get("acquired_ms"), record.get("uploaded_ms")),
        "submit": difference(record.get("submitted_ms"), before_submit),
        "present": difference(record.get("presented_ms"), record.get("submitted_ms")),
        "gpu": difference(record.get("gpu_done_ms"), record.get("submitted_ms")),
        "scanout": difference(record.get("scanout_ms"), record.get(out_key)),
    }


def summarize(trace):
    """Per-phase statistics and spike attribution from a desktop frame trace."""
    if trace.get("schema") != 1 or trace.get("frame_out") not in ("presented_ms", "gpu_done_ms"):
        raise ValueError("Not a schema-1 Strehl frame trace")
    out_key = trace["frame_out"]
    records = trace["records"]
    phases = []
    for index, phase in enumerate(trace["phases"]):
        rows = sorted((r for r in records if r["phase"] == index), key=lambda r: r["frame"])
        out = [r for r in rows if r.get(out_key) is not None]
        inputs = [r for r in out if r["events"] > 0 and r.get("input_ms") is not None]
        latency = [r[out_key] - r["input_ms"] for r in inputs]
        scanout = [r["scanout_ms"] - r["input_ms"] for r in inputs if r.get("scanout_ms") is not None]
        frame_time = [r[out_key] - r["begin_ms"] for r in out]
        interval = []
        for previous, current in zip(out, out[1:]):
            # Cadence of a continuous gesture: consecutive frames that both carry input.
            if current["frame"] == previous["frame"] + 1 and previous["events"] and current["events"]:
                interval.append(current[out_key] - previous[out_key])
        stage_values = {name: [] for name in STAGES}
        spikes = {"count": 0, "by_stage": {}, "worst": []}
        for record in out:
            stages = stages_of(record, out_key)
            for name, value in stages.items():
                if value is not None:
                    stage_values[name].append(value)
            total = record[out_key] - record["begin_ms"]
            late = record["events"] and record.get("input_ms") is not None \
                and record[out_key] - record["input_ms"] > FRAME_30
            if total > FRAME_60 or late:
                # The stage that took longest is the one charged with the spike;
                # scanout lies after frame out and is not charged.
                charged = {k: v for k, v in stages.items() if v is not None and k != "scanout"}
                stage = max(charged, key=charged.get)
                spikes["count"] += 1
                spikes["by_stage"][stage] = spikes["by_stage"].get(stage, 0) + 1
                spikes["worst"].append({
                    "frame": record["frame"], "frame_time_ms": round(total, 3),
                    "latency_ms": None if not record["events"] else round(record[out_key] - record["input_ms"], 3),
                    "stage": stage, "stage_ms": round(charged[stage], 3),
                    "textures": record.get("textures"), "texture_bytes": record.get("texture_bytes"),
                })
        spikes["worst"] = sorted(spikes["worst"], key=lambda s: -s["frame_time_ms"])[:8]
        problems = []
        if phase["missing_target"]:
            problems.append(f"{phase['missing_target']} events found no {phase['target']} target")
        if phase["injected"] + phase["missing_target"] != phase["scheduled"]:
            problems.append("not every scheduled event was played")
        if len(inputs) < 5:
            problems.append(f"only {len(inputs)} frames carried input")
        phases.append({
            "name": phase["name"], "kind": phase["kind"], "target": phase["target"],
            "frames": len(rows), "frames_out": len(out), "input_frames": len(inputs),
            "events": phase["injected"], "valid": not problems, "problems": problems,
            "latency": stats(latency),
            "latency_scanout": {**stats(scanout), "coverage": round(len(scanout) / len(inputs), 3) if inputs else 0.0},
            "frame_time": stats(frame_time),
            "interval": stats(interval),
            "stages": {name: stats(values) for name, values in stage_values.items() if values},
            "spikes": spikes,
        })
    return {
        "mode": trace["mode"], "frame_out": out_key, "build": trace.get("build"),
        "delay_ms": trace.get("delay_ms", 0), "script_sha256": hashlib.sha256(
            canonical(trace["script"]).encode("utf-8")).hexdigest(),
        "truncated": trace.get("truncated", False), "phases": phases,
    }


def print_summary(summary, stream=sys.stdout):
    print(f"mode {summary['mode']} (frame out = {summary['frame_out']}), build {summary['build']}, "
          f"test delay {summary['delay_ms']} ms", file=stream)
    head = f"{'phase':8} {'metric':16} {'n':>5} {'p50':>8} {'p95':>8} {'p99':>8} {'max':>8} {'>16.7':>6} {'>33':>5}"
    print(head, file=stream)
    for phase in summary["phases"]:
        for metric in ("latency", "latency_scanout", "frame_time", "interval"):
            s = phase[metric]
            if not s.get("n"):
                continue
            print(f"{phase['name']:8} {metric:16} {s['n']:5d} {s['p50_ms']:8.2f} {s['p95_ms']:8.2f} "
                  f"{s['p99_ms']:8.2f} {s['max_ms']:8.2f} {s['over_16_7ms']:6d} {s['over_33ms']:5d}", file=stream)
        spikes = phase["spikes"]
        by = ", ".join(f"{k} {v}" for k, v in sorted(spikes["by_stage"].items(), key=lambda kv: -kv[1]))
        print(f"{phase['name']:8} spikes {spikes['count']}" + (f" ({by})" if by else ""), file=stream)
        if not phase["valid"]:
            print(f"{phase['name']:8} INVALID: {'; '.join(phase['problems'])}", file=stream)


def compare(base, new, rel_tol, abs_tol):
    """(status, lines): 0 no regression, 1 regression, 2 not comparable."""
    base_s, new_s = base["summary"], new["summary"]
    problems = []
    if base_s["mode"] != new_s["mode"]:
        problems.append(f"modes differ: {base_s['mode']} vs {new_s['mode']}")
    if base_s["script_sha256"] != new_s["script_sha256"]:
        problems.append("the input scripts differ")
    if [p["name"] for p in base_s["phases"]] != [p["name"] for p in new_s["phases"]]:
        problems.append("the phases differ")
    for label, summary in (("base", base_s), ("new", new_s)):
        for phase in summary["phases"]:
            if not phase["valid"]:
                problems.append(f"{label} phase {phase['name']} invalid: {'; '.join(phase['problems'])}")
    if base.get("receipt", {}).get("size") != new.get("receipt", {}).get("size"):
        problems.append("canvas sizes differ")
    if problems:
        return 2, [f"NOT COMPARABLE: {p}" for p in problems]
    lines, regressed = [], False
    for old, cur in zip(base_s["phases"], new_s["phases"]):
        metrics = list(GATED)
        if old["latency_scanout"]["coverage"] >= 0.9 and cur["latency_scanout"]["coverage"] >= 0.9:
            metrics.append("latency_scanout")
        for metric in metrics:
            if not old[metric].get("n") or not cur[metric].get("n"):
                continue
            for q in ("p95_ms", "p99_ms"):
                limit = old[metric][q] * (1.0 + rel_tol) + abs_tol
                verdict = "REGRESSED" if cur[metric][q] > limit else "ok"
                regressed |= verdict != "ok"
                lines.append(f"{verdict:9} {old['name']:8} {metric:16} {q[:3]} {old[metric][q]:8.2f} -> "
                             f"{cur[metric][q]:8.2f} (limit {limit:.2f})")
    return (1 if regressed else 0), lines


def plain_path(value):
    """Catalog paths may carry the Windows extended-length prefix; compare without it."""
    return value[4:] if isinstance(value, str) and value.startswith("\\\\?\\") else value


def source_catalog(catalog, run, out):
    """The saved run's record alone, prefix-free, for check-display-performance's copier."""
    data = json.loads(catalog.read_text(encoding="utf-8"))

    def strip(value):
        if isinstance(value, dict):
            return {key: strip(item) for key, item in value.items()}
        if isinstance(value, list):
            return [strip(item) for item in value]
        return plain_path(value)

    wanted = run.resolve()
    records = [strip(r) for r in data.get("runs", [])
               if Path(plain_path(r.get("directory", ""))).resolve() == wanted]
    if len(records) != 1:
        raise SystemExit("--catalog must hold exactly one record for --run")
    path = out / "source-catalog.json"
    path.write_text(json.dumps({"layout": data.get("layout", {}), "runs": records}, indent=2), encoding="utf-8")
    return path


def load_display_audit():
    spec = importlib.util.spec_from_file_location(
        "display_performance", HERE / "check-display-performance.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(args):
    out = args.out.resolve()
    if out.exists():
        raise SystemExit("--out must be a fresh directory")
    if (args.run is None) == (args.capture_fixture is None):
        raise SystemExit("Give either --run SAVED_RUN (with --catalog) or --capture-fixture NAME")
    exe = args.exe.resolve(strict=True)
    out.mkdir(parents=True)
    receipt = {
        "exe": str(exe), "exe_sha256": digest(exe), "harness_sha256": digest(Path(__file__)),
        "mode": "window" if args.window else "offscreen", "size": args.size,
        "platform": platform.platform(), "processor": platform.processor(),
        "cpu_count": os.cpu_count(), "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "delay_ms": args.delay_ms, "evidence": "Timings are evidence only on an idle PC.",
    }
    if args.script:
        script = json.loads(args.script.read_text(encoding="utf-8"))
    elif args.capture_fixture is not None:
        script = CAPTURE_SCRIPT
    else:
        script = DEFAULT_SCRIPT
    script_path = out / "input-script.json"
    script_path.write_text(json.dumps(script, indent=2), encoding="utf-8")
    trace_path, png = out / "trace.json", out / "end.png"
    env = dict(os.environ)
    for key in [k for k in env if k.startswith("STREHL_")]:
        del env[key]  # Only the harness's own switch reaches the desktop.
    if args.delay_ms:
        env[DELAY_ENV] = str(args.delay_ms)
    # A switch under test (an arm), named on the command line and recorded.
    for item in args.env or []:
        key, _, value = item.partition("=")
        if not key.startswith("STREHL_") or not _:
            raise SystemExit(f"--env takes STREHL_NAME=VALUE, not {item!r}")
        env[key] = value
    receipt["env"] = list(args.env or [])
    receipt["clear_to_ground"] = bool(args.clear_to_ground)
    receipt["crop_tool"] = args.crop_tool
    receipt["overlay"] = args.overlay
    protected = {}
    if args.run is not None:
        if args.catalog is None:
            raise SystemExit("--run requires --catalog (the catalog that holds that saved run)")
        audit = load_display_audit()
        # The same isolated copy as check-display-performance.py: the photo, its
        # log, edits and masters, no RAWs; the catalog names only that copy.
        copied_from = source_catalog(args.catalog.resolve(), args.run, out)
        fixture, state, protected = audit.prepare_fixture(args.run.resolve(), copied_from, out)
        catalog = state / "Strehl" / "projects.json"
        if args.second_run is not None:
            # A photograph to go to: its own copy. The desktop makes the stacks from the two runs.
            (out / "second").mkdir()
            second = source_catalog(args.catalog.resolve(), args.second_run, out / "second")
            _, _, more = audit.prepare_fixture(args.second_run.resolve(), second, out / "second")
            protected |= more
            book = json.loads(catalog.read_text(encoding="utf-8"))
            book["runs"] += json.loads(
                (out / "second/state/Strehl/projects.json").read_text(encoding="utf-8"))["runs"]
            catalog.write_text(json.dumps(book, indent=2), encoding="utf-8")
        target = ["--open-run", str(fixture), "--route", args.route or "stack"]
        if args.clear_to_ground:
            target.append("--clear-to-ground")
        if args.crop_tool is not None:
            target += ["--crop-tool", args.crop_tool]
        if args.overlay is not None:
            target += ["--overlay", args.overlay]
        receipt["fixture"] = {"run": str(args.run.resolve()), "copied_inputs_sha256": protected}
    else:
        state = out / "state"
        (state / "Strehl").mkdir(parents=True)
        catalog = state / "Strehl" / "projects.json"
        target = ["--route", args.route or "capture", "--capture-fixture", args.capture_fixture]
        receipt["fixture"] = {"capture_fixture": args.capture_fixture}
    # The state above is scratch, so both would be; named, they need no default.
    if args.capture_settings is not None:
        target += ["--capture-settings", str(args.capture_settings.resolve(strict=True))]
    if args.output_dir is not None:
        target += ["--output-dir", str(args.output_dir.resolve())]
    if args.agent_session_out is not None:
        target += [*(["--agent"] if args.window else []),
                   "--agent-session-out", str(args.agent_session_out.resolve())]
    env["LOCALAPPDATA"] = str(state)
    env["XDG_STATE_HOME"] = str(state)
    trace_args = ["--input-script", str(script_path), "--frame-trace", str(trace_path)]
    if args.window:
        command = [str(exe), *target, "--catalog", str(catalog), "--size", args.size,
                   "--screenshot", str(png), *trace_args]
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        with (out / "desktop.log").open("wb") as log:
            process = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                     env=env, timeout=300, creationflags=flags)
        status = process.returncode
    else:
        command = [sys.executable, "-I", str(CONTROL), "--exe", str(exe), "screenshot", *target,
                   "--catalog", str(catalog), "--size", args.size, "--png", str(png), *trace_args]
        process = subprocess.run(command, capture_output=True, text=True, env=env)
        (out / "control.json").write_text(process.stdout + process.stderr, encoding="utf-8")
        status = process.returncode
    receipt["command"] = command
    receipt["exit_code"] = status
    if status != 0 or not trace_path.is_file():
        (out / "result.json").write_text(json.dumps({"schema": 1, "receipt": receipt}, indent=2), encoding="utf-8")
        raise SystemExit(f"Traced launch failed (exit {status}); inspect {out}")
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    summary = summarize(trace)
    if protected:
        receipt["copied_inputs_unchanged"] = all(
            digest(Path(path)) == value for path, value in protected.items())
    result = {"schema": 1, "receipt": receipt, "trace": str(trace_path), "summary": summary}
    (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print_summary(summary)
    print(f"result: {out / 'result.json'}")
    return 0 if all(p["valid"] for p in summary["phases"]) else 1


def capture_fixture(name):
    """A Capture fixture: plan, flight or glance, with an optional +variant."""
    if name.split("+", 1)[0] not in ("plan", "flight", "glance"):
        raise argparse.ArgumentTypeError("use plan, flight or glance, optionally with +variant")
    return name


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    go = commands.add_parser("run", help="one traced launch on an isolated copy")
    go.add_argument("--exe", required=True, type=Path)
    go.add_argument("--out", required=True, type=Path, help="fresh directory for the copy, trace and result")
    go.add_argument("--run", type=Path, help="saved render directory (copied; RAWs are not)")
    go.add_argument("--catalog", type=Path, help="catalog holding --run (read only)")
    go.add_argument("--second-run", type=Path,
                    help="another render of the same catalog (copied), to go to")
    go.add_argument("--agent-session-out", type=Path,
                    help="publish a session here, so that commands can be sent while the script plays")
    go.add_argument("--capture-fixture", type=capture_fixture,
                    help="plan, flight or glance, optionally with a +variant (plan+program)")
    go.add_argument("--capture-settings", type=Path, help="a scratch Capture settings file for the desktop")
    go.add_argument("--output-dir", type=Path, help="a scratch folder for the desktop's results")
    go.add_argument("--route", help="station to open (default stack for --run, capture for a fixture)")
    go.add_argument("--size", default="1680x1050")
    go.add_argument("--clear-to-ground", action="store_true",
                    help="Develop with the Heal tool's Clear to ground mode out (its dots ruled)")
    go.add_argument("--crop-tool", metavar="STATE",
                    help="Develop with crop and straighten out (open, head, other-head, turning=DEG); its "
                         "straighten slider is the script's scrub target, its canvas the photo target")
    go.add_argument("--overlay", choices=["develop-key-area", "develop-key-marks", "develop-lasso",
                                         "develop-steps"],
                    help="Develop with Backdrop out on a key area, with Clipping on too, or with the lasso out")
    go.add_argument("--script", type=Path, help="input script JSON (default: the built-in scrub, zoom, pan)")
    go.add_argument("--window", action="store_true", help="open a real native window (owed on an idle PC)")
    go.add_argument("--env", action="append", metavar="STREHL_NAME=VALUE",
                    help="pass one STREHL_ switch to the desktop (an arm; repeatable)")
    go.add_argument("--delay-ms", type=int, default=0,
                    help=f"test only: {DELAY_ENV}, a per-frame delay to make the gate fail")
    show = commands.add_parser("summarize", help="statistics of a desktop trace.json")
    show.add_argument("trace", type=Path)
    gate = commands.add_parser("compare", help="gate NEW against BASE result.json")
    gate.add_argument("base", type=Path)
    gate.add_argument("new", type=Path)
    gate.add_argument("--rel-tol", type=float, default=0.10, help="relative p95/p99 allowance (default 0.10)")
    gate.add_argument("--abs-tol-ms", type=float, default=1.0, help="absolute allowance in ms (default 1.0)")
    args = parser.parse_args(argv)
    if args.command == "run":
        return run(args)
    if args.command == "summarize":
        summary = summarize(json.loads(args.trace.read_text(encoding="utf-8")))
        print_summary(summary)
        return 0
    base = json.loads(args.base.read_text(encoding="utf-8"))
    new = json.loads(args.new.read_text(encoding="utf-8"))
    status, lines = compare(base, new, args.rel_tol, args.abs_tol_ms)
    for line in lines:
        print(line)
    print({0: "PASS: no p95/p99 regression beyond tolerance",
           1: "FAIL: regression beyond tolerance", 2: "NOT COMPARABLE"}[status])
    return status


if __name__ == "__main__":
    raise SystemExit(main())
