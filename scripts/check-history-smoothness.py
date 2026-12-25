#!/usr/bin/env python3
"""Is Develop as smooth with the history file as without it, while the history works (rule 51)?

  python scripts/check-history-smoothness.py --exe Strehl.exe --history-program strehl-history.exe \\
      --run RUN --catalog projects.json --out FRESH [--lines 10 5000] [--pairs 5] [--window] [--list]

The arms are the same build with STREHL_EDIT_HISTORY=on and without it, in turns. In both, a hand drags
Exposure six times, moves the photograph and presses Ctrl+Z eight times, and an agent adds a step to the
same history from outside every half second. So the history's thread reads, adds and saves while the hand
moves. It is done with a history of 10 lines and with one of 5,000. With --list the Versions tab is open,
where the steps are listed; there is no slider there, so the photograph is moved and nothing is undone.

It does not send commands through the control interface: the window waits for each of those, and that wait
is known and owed.

Run it on an idle PC only. RUN is only read. Every desktop gets its own copy, settings, results folder and
state under --out. It does not start unless LOCALAPPDATA is a scratch folder.
Exit 0: no regression in the median pair; 1: a regression; 2: a launch failed, or the history did not work.
"""
import argparse
import ctypes
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARNESS = HERE / "check-smoothness.py"
ON = "STREHL_EDIT_HISTORY=on"
DRAGS = 6
PAN = {"name": "pan", "kind": "pan", "steps": 240, "radius": 0.2, "interval_ms": 8}
UNDO = {"name": "undo", "kind": "undo", "steps": 8, "interval_ms": 250}
DRAG = {"kind": "scrub", "press": True, "steps": 120, "interval_ms": 8}


def input_script(listed):
    if listed:
        phases = [PAN | {"name": f"pan {i}"} for i in range(DRAGS)]
    else:
        # In turns to the one end of the slider and to the other: a drag that ends where it began is no step.
        phases = [DRAG | {"name": f"drag {i}", "passes": 3 - i % 2} for i in range(DRAGS)] + [PAN, UNDO]
    return {"schema": 1, "settle_ms": 700, "phases": phases}


def real_folder():
    """Where this user's programs keep their settings, whatever the environment says. Only its name is asked."""
    if os.name != "nt":
        return Path.home() / ".local" / "state"
    name = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x1C, None, 0, name)  # the local application data
    return Path(name.value or Path.home() / "AppData" / "Local")


def scratch_or_stop():
    here = os.environ.get("LOCALAPPDATA")
    same = here and os.path.normcase(os.path.abspath(here)) == os.path.normcase(os.path.abspath(real_folder()))
    if not here or same:
        raise SystemExit("Set LOCALAPPDATA to a scratch folder first: a desktop that is started here must not "
                         "read this user's own settings, which may switch lamps and heating. Nothing was started")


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


def ask(program, edits, call, **more):
    """One question to the one model, as an agent."""
    asked = json.dumps({"call": call, "edits": str(edits), "by": {"kind": "agent", "name": "check"}} | more)
    got = json.loads(subprocess.run([program], input=asked, capture_output=True, text=True,
                                    encoding="utf-8").stdout)
    if "refused" in got:
        raise RuntimeError(got["refused"])
    return got


def an_agents_step(program, edits, tint):
    now = ask(program, edits, "begin")
    settings = now["settings"]
    settings["global"]["tint"] = tint
    end = {"seen": now["last"], "seen_check": now["check"], "from": now["last"], "from_check": now["check"]}
    return ask(program, edits, "step", settings=settings, **end)


def a_history(program, edits, lines):
    """So many lines beside the copy: two by the model, and the second again and again, each with its check."""
    path = edits.with_name(edits.name.replace(".strehl-edits.json", ".strehl-history.jsonl"))
    path.unlink(missing_ok=True)
    an_agents_step(program, edits, 0.1)
    text = path.read_text(encoding="utf-8").splitlines()
    line = json.loads(text[-1])
    check = line.pop("check")
    for n in range(line["n"] + 1, lines):
        line["changes"][0] |= {"was": line["changes"][0]["now"], "now": 0.1 if n % 2 else 0.2}
        line |= {"n": n, "prev": check, "seen": n - 1}
        body = json.dumps(line, separators=(",", ":"), ensure_ascii=False)[:-1]
        check = hashlib.sha256(body.encode()).hexdigest()[:16]
        text.append(f'{body},"check":"{check}"}}')
    path.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    got = ask(program, edits, "settings")
    if got["noticed"] or got["read_only"] or got["last"] != lines - 1:
        raise RuntimeError(f"the made history does not read: {got['noticed'] or got['read_only'] or got['last']}")
    return path


class Agent(threading.Thread):
    """Adds a step to the photograph of a running desktop every `every` seconds."""

    def __init__(self, program, edits, every):
        super().__init__(daemon=True)
        self.program, self.edits, self.every = program, edits, every
        self.over, self.added, self.error = threading.Event(), 0, None

    def run(self):
        history = self.edits.with_name(self.edits.name.replace(".strehl-edits.json", ".strehl-history.jsonl"))
        while not history.exists() and not self.over.wait(0.1):
            pass
        while not self.over.wait(self.every):
            try:
                an_agents_step(self.program, self.edits, 1.0 + self.added % 9)
                self.added += 1
            except RuntimeError as error:
                self.error = error


def worked(history, before, arm, drags):
    """Did the history work while the hand moved? In the arm that is on, each drag is a step of the person's,
    with an agent's among them, and the desktop saved; in the other it wrote nothing."""
    lines = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()[before:]]
    steps = [line["by"]["kind"] for line in lines if line["do"] == "step"]
    saved = any(line["do"] == "saved" for line in lines)
    mine = [i for i, kind in enumerate(steps) if kind == "person"]
    if arm == "off":
        return not mine and not saved and "agent" in steps
    among = steps[mine[0]:mine[-1]] if drags and mine else steps
    return saved and len(mine) == drags and "agent" in among


def one_launch(args, copy, catalog, photo, script, out, arm, program, lines):
    settings, results = out.parent / "settings.json", out.parent / "results"
    settings.write_text("{}", encoding="utf-8")
    results.mkdir(exist_ok=True)
    command = [sys.executable, str(HARNESS), "run", "--exe", str(args.exe), "--run", str(copy),
               "--catalog", str(catalog), "--route", "develop", "--script", str(script), "--out", str(out),
               "--capture-settings", str(settings), "--output-dir", str(results)]
    command += ["--window"] if args.window else []
    command += ["--overlay", "develop-steps"] if args.list else []
    command += ["--env", ON] if arm == "on" else []
    there = (out / "fixture" / photo.relative_to(copy)).with_suffix(".strehl-edits.json")
    agent = Agent(program, there, args.every)
    agent.start()
    code = subprocess.run(command).returncode
    agent.over.set()
    agent.join()
    if code or agent.error:
        print(f"{out.name}: the launch ended with {code}; the agent: {agent.error}", file=sys.stderr)
        return None
    drags = 0 if args.list else DRAGS
    if not worked(there.with_name(photo.stem + ".strehl-history.jsonl"), lines, arm, drags):
        print(f"{out.name}: the history did not work while the hand moved, so this says nothing", file=sys.stderr)
        return None
    return json.loads((out / "result.json").read_text(encoding="utf-8"))["summary"]["phases"]


def more(off, on):
    """What the arm that is on takes longer, p95 in ms, by gesture: the worst of the phases of its name."""
    found = {}
    for a, b in zip(off, on, strict=True):
        for what in ("latency", "frame_time"):
            key = (a["name"].split()[0], what)
            found[key] = max(found.get(key, float("-inf")), b[what]["p95_ms"] - a[what]["p95_ms"])
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("--exe", "--history-program", "--run", "--catalog", "--out"):
        parser.add_argument(name, required=True, type=Path)
    parser.add_argument("--pairs", type=int, default=5)
    parser.add_argument("--lines", type=int, nargs="+", default=[10, 5000], help="how long the history is")
    parser.add_argument("--every", type=float, default=0.5, help="seconds between two steps of the agent")
    parser.add_argument("--window", action="store_true")
    parser.add_argument("--list", action="store_true", help="with the Versions tab open, where the steps are listed")
    args = parser.parse_args(argv)
    scratch_or_stop()
    program = str(args.history_program.resolve(strict=True))
    out = args.out.resolve()
    out.mkdir(parents=True)
    copy, catalog, photo = a_copy(args.run.resolve(strict=True), args.catalog, out)
    script = out / "script.json"
    script.write_text(json.dumps(input_script(args.list)), encoding="utf-8")
    failed = False
    for lines in args.lines:
        a_history(program, photo.with_suffix(".strehl-edits.json"), lines)
        pairs = {}
        for pair in range(args.pairs):
            got = {}
            for arm in (("off", "on") if pair % 2 == 0 else ("on", "off")):
                got[arm] = one_launch(args, copy, catalog, photo, script, out / f"{lines}-{pair}-{arm}", arm,
                                      program, lines)
                if got[arm] is None:
                    return 2
            for key, value in more(got["off"], got["on"]).items():
                pairs.setdefault(key, []).append(value)
        for (gesture, what), values in pairs.items():
            middle = statistics.median(values)
            failed |= middle > 1.0
            print(f"{lines} lines, {gesture}, {what} p95, on minus off: median {middle:+.2f} ms of "
                  f"{[round(v, 2) for v in values]}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
