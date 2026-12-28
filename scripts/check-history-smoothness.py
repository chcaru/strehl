#!/usr/bin/env python3
"""Is Develop as smooth with the history file as without it, while the history works (rule 51)?

  python scripts/check-history-smoothness.py --exe Strehl.exe --history-program strehl-history.exe \\
      --run RUN --second-run RUN2 --catalog projects.json --out FRESH [--ways ...] [--lines 10 5000]
      [--pairs 5] [--same 3] [--window] [--list]

The arms are the same build with STREHL_EDIT_HISTORY=on and without it, in turns, with a history of 10 lines
and with one of 5,000. Three ways to work are played in both:

  outside   a hand drags Exposure six times, moves the photograph and presses Ctrl+Z eight times, and an agent
            adds a step to the same history from outside every half second
  commands  the hand drags and moves the photograph in turns, and an agent sends a command a second through
            the control interface
  leaving   the hand moves the photograph; an agent changes it and goes to the other photograph at once,
            again and again

With --list the Versions tab is open, where the steps are listed; there is no slider there, so the photograph
is moved and nothing is undone. That is for the first way only.

The verdict. Of each gesture four things are read: p95 and p99 of its repeats, the middle one of six; the
longest frame of the launch; and how many frames took over 33 ms. The median of the pairs counts, against
LIMITS. First the arm without the history is run against itself: if that comes out beyond a limit too, the PC
is not quiet enough and there is no verdict.
A REGRESSION is believed when it comes twice. Repeat a bad verdict once: two equal builds on a PC that wanders by
2 ms were called one in 18 of 300 made runs, each with the arm without the history steady.

Run it on an idle PC only. RUN is only read. Every desktop gets its own copy, settings, results folder and
state under --out. It does not start unless LOCALAPPDATA is a scratch folder.
Exit 0: no regression; 1: a regression; 2: a launch failed, the history did not work, or the PC was restless.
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


WAYS = ("outside", "commands", "leaving")
# What the arm that is on may take longer, in ms; and how many more frames of over 33 ms a launch may have.
LIMITS = {"p95": 1.0, "p99": 2.0, "longest": 17.0, "late": 1.0}
ENOUGH = 40  # of fewer values p95 and p99 are hardly more than the longest


def input_script(way, listed=False):
    if listed:
        phases = [PAN | {"name": f"pan {i}"} for i in range(DRAGS)]
    elif way == "leaving":
        phases = [PAN | {"name": f"leaving {i}"} for i in range(DRAGS)]
    else:
        # In turns to the one end of the slider and to the other: a drag that ends where it began is no step.
        phases = [DRAG | {"name": f"drag {i}", "passes": 3 - i % 2} for i in range(DRAGS)]
        if way == "commands":
            # A command that was sent during a drag is stale; it lands while the photograph is moved.
            phases = [p for i, drag in enumerate(phases) for p in (drag, PAN | {"name": f"pan {i}"})]
        else:
            phases += [PAN, UNDO]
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
    spare = path.with_name(path.name.replace(".jsonl", ".spare.jsonl"))
    for old in (path, spare):
        old.unlink(missing_ok=True)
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
    for there in (path, spare):     # as it is after every line: the second copy has them all
        there.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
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


class Commander(threading.Thread):
    """Sends commands to a running desktop, as an agent does; `leave` sends it to the other photograph too."""

    def __init__(self, exe, session, leave):
        super().__init__(daemon=True)
        self.exe, self.session, self.leave = str(exe), session, leave
        self.over, self.done, self.left, self.error = threading.Event(), 0, 0, None

    def send(self, session, request=None):
        command = [self.exe, "--control", "--session", session, *(["--request", "-"] if request else [])]
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        got = subprocess.run(command, input=json.dumps(request).encode() if request else b"", capture_output=True,
                             timeout=60, creationflags=flags)
        return json.loads(got.stdout)

    def do(self, session, make):
        """One command on what stands; a stale one is made again."""
        while not self.over.is_set():
            now = self.send(session)["data"]
            asked = {"expected_revision": now["revision"], "author": "check", "command": make(now["result"])}
            got = self.send(session, asked)
            if not got.get("error"):
                return True
            self.error = got["error"]
        return False

    def tint(self, now):
        settings = now["development"]["global"] | {"tint": 1.0 + self.done % 9}
        return {"operation": "set_adjustments", "adjustments": settings}

    def other(self, now):
        """The two photographs in turns; the first time it may be the one that is open."""
        runs = [(node["id"], run["index"]) for node in now["projects"] for run in node["revisions"]]
        stack, run = sorted(runs)[self.left % 2]
        return {"operation": "select_run", "stack_id": stack, "run_index": run}

    def run(self):
        while not self.session.exists():
            if self.over.wait(0.1):
                return
        session = json.loads(self.session.read_text(encoding="utf-8"))["session"]
        while not self.over.wait(1.0):
            try:
                if self.send(session)["data"]["result"]["photo_ready"]:
                    self.done += self.do(session, self.tint)
                    self.left += self.leave and self.do(session, self.other)
            except (ValueError, KeyError, subprocess.SubprocessError) as error:
                self.error = error  # it closes, or it did not answer: what was done counts


def worked(history, before, arm, drags):
    """Did the history work while the hand moved? In the arm that is on, each drag is a step of the person's,
    with an agent's among them, and the desktop saved; in the other it wrote nothing."""
    try:
        lines = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()[before:]]
    except FileNotFoundError:
        lines = []
    steps = [line["by"]["kind"] for line in lines if line["do"] == "step"]
    saved = any(line["do"] == "saved" for line in lines)
    mine = [i for i, kind in enumerate(steps) if kind == "person"]
    if arm == "off":
        return not mine and not saved
    among = steps[mine[0]:mine[-1]] if drags and mine else steps
    return saved and len(mine) == drags and "agent" in among


def only_between_photographs(result):
    """A move that finds no photograph while the next one is loaded is no fault of the launch."""
    try:
        phases = json.loads(result.read_text(encoding="utf-8"))["summary"]["phases"]
    except (OSError, KeyError):
        return False
    return all("found no photo target" in said for phase in phases for said in phase["problems"])


def one_launch(args, way, copies, catalog, script, out, arm, program, lines):
    settings, results = out.parent / "settings.json", out.parent / "results"
    settings.write_text("{}", encoding="utf-8")
    results.mkdir(exist_ok=True)
    copy, photo = copies[0]
    command = [sys.executable, str(HARNESS), "run", "--exe", str(args.exe), "--run", str(copy),
               "--catalog", str(catalog), "--route", "develop", "--script", str(script), "--out", str(out),
               "--capture-settings", str(settings), "--output-dir", str(results)]
    command += ["--window"] if args.window else []
    command += ["--overlay", "develop-steps"] if args.list else []
    command += ["--env", ON] if arm == "on" else []
    there = (out / "fixture" / photo.relative_to(copy)).with_suffix(".strehl-edits.json")
    if way == "outside":
        agent = Agent(program, there, args.every)
    else:
        session = out.parent / f"{out.name}-session.json"
        command += ["--agent-session-out", str(session)]
        command += ["--second-run", str(copies[1][0])] if way == "leaving" else []
        agent = Commander(args.exe, session, way == "leaving")
    agent.start()
    code = subprocess.run(command).returncode
    agent.over.set()
    agent.join()
    if code and not (way == "leaving" and only_between_photographs(out / "result.json")):
        print(f"{out.name}: the launch ended with {code}; the agent: {agent.error}", file=sys.stderr)
        return None
    drags = 0 if args.list or way == "leaving" else DRAGS
    did = {"outside": lambda: agent.added, "commands": lambda: agent.done, "leaving": lambda: agent.left}[way]()
    if did < 4 or not worked(there.with_name(photo.stem + ".strehl-history.jsonl"), lines, arm, drags):
        print(f"{out.name}: the agent did {did} things and the history did not work as it should while the hand "
              f"moved, so this says nothing; last said: {agent.error}", file=sys.stderr)
        return None
    return json.loads((out / "result.json").read_text(encoding="utf-8"))["summary"]["phases"]


def reading(phases):
    """One launch in numbers, by gesture: the middle one of its repeats, the longest frame, the late ones."""
    gestures = {}
    for phase in phases:
        for what in ("latency", "frame_time", "interval"):
            if phase.get(what, {}).get("n"):
                gestures.setdefault((phase["name"].split()[0], what), []).append(phase[what])
    found = {}
    for key, got in gestures.items():
        if all(one["n"] >= ENOUGH for one in got):
            for name in ("p95", "p99"):
                found[*key, name] = statistics.median(one[f"{name}_ms"] for one in got)
        found[*key, "longest"] = max(one["max_ms"] for one in got)
        found[*key, "late"] = sum(one["over_33ms"] for one in got)
    return found


def middle(pairs):
    """What the second launch of each pair has more than the first, the median of the pairs."""
    both = [(reading(a), reading(b)) for a, b in pairs]
    keys = set.intersection(*(set(a) & set(b) for a, b in both))
    return {key: statistics.median(b[key] - a[key] for a, b in both) for key in sorted(keys)}


def verdict(same, pairs):
    """0, 1 or 2 as the program ends, and the lines to print. `same` are pairs of the arm that is off."""
    noise, more = middle(same), middle(pairs)
    lines = []
    restless = [key for key in more if abs(noise.get(key, 0.0)) > LIMITS[key[2]]]
    worse = [key for key in more if more[key] > LIMITS[key[2]]]
    for key in more:
        gesture, what, name = key
        unit = " frames" if name == "late" else " ms"
        lines.append(f"{'WORSE ' if key in worse else ''}{gesture}, {what}, {name}: {more[key]:+.2f}{unit} "
                     f"(the same arm twice: {noise.get(key, 0.0):+.2f}; limit {LIMITS[name]:g})")
    if restless:
        lines.append(f"No verdict: the same program run twice differs beyond the limit in {len(restless)} "
                     "readings, so this PC is not quiet enough")
        return 2, lines
    lines.append("REGRESSION. Repeat it once before you believe it" if worse else "no regression")
    return int(bool(worse)), lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("--exe", "--history-program", "--run", "--catalog", "--out"):
        parser.add_argument(name, required=True, type=Path)
    parser.add_argument("--second-run", type=Path, help="the photograph to go to (for the way leaving)")
    parser.add_argument("--ways", nargs="+", choices=WAYS, default=list(WAYS))
    parser.add_argument("--pairs", type=int, default=5)
    parser.add_argument("--same", type=int, default=3, help="pairs of the arm that is off, against itself")
    parser.add_argument("--lines", type=int, nargs="+", default=[10, 5000], help="how long the history is")
    parser.add_argument("--every", type=float, default=0.5, help="seconds between two steps from outside")
    parser.add_argument("--window", action="store_true")
    parser.add_argument("--list", action="store_true", help="with the Versions tab open, where the steps are listed")
    args = parser.parse_args(argv)
    scratch_or_stop()
    if args.list:
        args.ways = ["outside"]
    if "leaving" in args.ways and args.second_run is None:
        parser.error("the way leaving needs --second-run")
    if min(args.pairs, args.same) < 1:
        parser.error("at least one pair of each")
    args.exe = args.exe.resolve(strict=True)
    program = str(args.history_program.resolve(strict=True))
    out = args.out.resolve()
    out.mkdir(parents=True)
    copies, books = [], []
    for number, run in enumerate(r for r in (args.run, args.second_run) if r is not None):
        (out / f"photo-{number}").mkdir()
        copy, book, photo = a_copy(run.resolve(strict=True), args.catalog, out / f"photo-{number}")
        copies.append((copy, photo))
        books += json.loads(book.read_text(encoding="utf-8"))["runs"]
    catalog = out / "projects.json"
    catalog.write_text(json.dumps({"layout": {}, "runs": books, "nodes": []}), encoding="utf-8")
    worst = 0
    for way in args.ways:
        script = out / f"script-{way}.json"
        script.write_text(json.dumps(input_script(way, args.list)), encoding="utf-8")
        for lines in args.lines:
            for _, photo in copies:
                a_history(program, photo.with_suffix(".strehl-edits.json"), lines)

            def launch(name, arm):
                return one_launch(args, way, copies, catalog, script, out / f"{way}-{lines}-{name}", arm,
                                  program, lines)

            # The first launch finds nothing in memory yet, so it is thrown away.
            if launch("warm", "off") is None:
                return 2
            same, pairs = [], []
            for pair in range(args.same):
                same.append((launch(f"same-{pair}-a", "off"), launch(f"same-{pair}-b", "off")))
            for pair in range(args.pairs):
                got = {}
                for arm in (("off", "on") if pair % 2 == 0 else ("on", "off")):
                    got[arm] = launch(f"{pair}-{arm}", arm)
                pairs.append((got["off"], got["on"]))
            if any(one is None for pair in same + pairs for one in pair):
                return 2
            code, said = verdict(same, pairs)
            worst = max(worst, code)
            print("\n".join(f"{way}, {lines} lines: {line}" for line in said), flush=True)
    return worst


if __name__ == "__main__":
    sys.exit(main())
