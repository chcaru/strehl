"""Controls for the smoothness script of the history file. Nothing here is a timing, and no desktop starts.

  python scripts/test-check-history-smoothness.py [--program strehl-history.exe]
"""
import contextlib
import importlib.util
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
PROGRAM = None


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


smooth = load("check_history_smoothness", "check-history-smoothness.py")
harness = load("check_smoothness", "check-smoothness.py")
controls = load("test_check_smoothness", "test-check-smoothness.py")


class Scratch(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.dir = Path(holder.name).resolve()

    def the_run(self):
        """A saved render made of a few bytes, and the arguments that name it."""
        run = self.dir / "render"
        run.mkdir()
        (run / "photo.tiff").write_bytes(b"photo")
        (run / "run.json").write_text("{}", encoding="utf-8")
        record = {"directory": str(run), "output": str(run / "photo.tiff"), "log": str(run / "run.json")}
        (self.dir / "all.json").write_text(json.dumps({"runs": [record]}), encoding="utf-8")
        for name in ("Strehl.exe", "history.exe"):
            (self.dir / name).write_bytes(b"")
        return ["--exe", str(self.dir / "Strehl.exe"), "--history-program", str(self.dir / "history.exe"),
                "--run", str(run), "--catalog", str(self.dir / "all.json"), "--out", str(self.dir / "out")]

    def test_it_does_not_start_on_the_users_own_settings(self):
        args = self.the_run()
        real = str(smooth.real_folder())
        for folder in (None, "", real, real.upper() + os.sep):
            env = {k: v for k, v in os.environ.items() if k != "LOCALAPPDATA"}
            env |= {} if folder is None else {"LOCALAPPDATA": folder}
            if folder == real.upper() + os.sep and os.name != "nt":
                continue
            with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(subprocess, "run") as run:
                with self.assertRaisesRegex(SystemExit, "scratch folder first"):
                    smooth.main(args)
                run.assert_not_called()
        self.assertFalse((self.dir / "out").exists())

    def launches(self, slow, *more):
        """The whole script with a harness that is made up: its own results, and no desktop. `slow` says what a
        frame takes in the arm that is on. The numbers come from the harness's own summary of a made trace."""
        commands = []

        def pretend(command, **_):
            commands.append(command)
            out = Path(command[command.index("--out") + 1])
            out.mkdir()
            ms = slow if smooth.ON in command else 4.0
            phases = harness.summarize(controls.trace(update_ms=ms))["phases"]
            (out / "result.json").write_text(json.dumps({"summary": {"phases": phases}}), encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)

        said = io.StringIO()
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.dir)}), \
                mock.patch.object(smooth, "a_history"), mock.patch.object(smooth, "Agent") as agent, \
                mock.patch.object(smooth, "Commander") as commander, \
                mock.patch.object(smooth, "worked", return_value=True), \
                mock.patch.object(subprocess, "run", pretend), contextlib.redirect_stdout(said):
            for one in (agent, commander):
                one.return_value.configure_mock(error=None, added=9, done=9, left=9)
            args = self.the_run()
            code = smooth.main(args + ["--second-run", args[5], "--pairs", "2", "--same", "1", *more])
        return code, said.getvalue(), commands

    def test_every_way_runs_with_scratch_settings_and_a_working_history(self):
        code, said, commands = self.launches(9.0)
        self.assertEqual(code, 1, "five milliseconds more are a regression")
        self.assertIn("outside, 5000 lines: WORSE scrub, frame_time, p95: +5.00 ms (the same arm twice: +0.00; "
                      "limit 1)", said)
        for way in smooth.WAYS:
            self.assertIn(f"{way}, 10 lines: REGRESSION. Repeat it once before you believe it", said)
        self.assertEqual(len(commands), 3 * 2 * (1 + 2 * 1 + 2 * 2))
        for command in commands:
            for name in ("--capture-settings", "--output-dir"):
                self.assertIn(self.dir / "out", Path(command[command.index(name) + 1]).parents)
            harness_args = command[command.index("run"):]  # and the harness takes them
            with mock.patch.object(harness, "run", return_value=0) as run:
                harness.main(harness_args)
                run.assert_called_once()
        self.assertEqual(sum("--second-run" in c for c in commands), len(commands) // 3)

    def test_the_same_speed_is_no_regression(self):
        code, said, _ = self.launches(4.0, "--ways", "outside")
        self.assertEqual((code, said.count("no regression")), (0, 2))

    # The review's gate.py: made numbers, through the script's own verdict.

    def arm(self, wander, hitches=0, one=0.0):
        """One launch: six drags of 100 frames of about 8 ms, each drag a little off, `hitches` frames of each
        late by 200 ms; `one` is a single frame of the whole launch."""
        phases = []
        for i in range(smooth.DRAGS):
            off = self.rng.gauss(0, wander)
            frames = [8 + off + abs(self.rng.gauss(0, 1)) for _ in range(100)]
            for at in self.rng.sample(range(100), hitches):
                frames[at] += 200.0
            if i == 3:
                frames[50] += one
            got = harness.stats(frames)
            phases.append({"name": f"drag {i}", "latency": got, "frame_time": got})
        return phases

    def says(self, wander, **on):
        same = [(self.arm(wander), self.arm(wander)) for _ in range(3)]
        return smooth.verdict(same, [(self.arm(wander), self.arm(wander, **on)) for _ in range(5)])

    def test_two_long_frames_in_every_drag_are_a_regression(self):
        self.rng = random.Random(1)
        for on in ({"hitches": 2}, {"hitches": 1}, {"one": 200.0}):
            code, lines = self.says(0.1, **on)
            self.assertEqual(code, 1, (on, lines))

    def test_equal_builds_pass_a_hundred_times_in_a_hundred(self):
        self.rng = random.Random(2)
        self.assertEqual([self.says(0.5)[0] for _ in range(100)], [0] * 100)

    def test_a_pc_that_is_not_quiet_gives_no_verdict(self):
        self.rng = random.Random(3)
        same = [(self.arm(0.1), self.arm(0.1, hitches=2)) for _ in range(3)]
        code, lines = smooth.verdict(same, [(self.arm(0.1), self.arm(0.1)) for _ in range(5)])
        self.assertEqual(code, 2)
        self.assertIn("not quiet enough", lines[-1])

    def test_the_hand_drags_a_slider_and_undoes(self):
        phases = smooth.input_script("outside")["phases"]
        for way in ("outside", "commands"):
            drags = [p for p in smooth.input_script(way)["phases"] if p["kind"] == "scrub" and p.get("press")]
            self.assertEqual(len(drags), smooth.DRAGS)
            for one, next_one in zip(drags, drags[1:]):
                self.assertNotEqual(one["passes"] % 2, next_one["passes"] % 2, "it ends where the last one did")
        self.assertGreaterEqual(next(p["steps"] for p in phases if p["kind"] == "undo"), smooth.DRAGS)
        self.assertEqual({p["kind"] for p in smooth.input_script("outside", True)["phases"]}, {"pan"})

    def test_a_command_that_is_stale_is_sent_again(self):
        sent = []

        def reply(_, request=None):
            if request is None:
                return {"data": {"revision": len(sent), "result": {"development": {"global": {"exposure": 0.5}}}}}
            sent.append(request)
            return {"data": {}, "error": "stale"} if len(sent) == 1 else {"data": {}}

        agent = smooth.Commander("Strehl.exe", self.dir / "session", False)
        with mock.patch.object(agent, "send", reply):
            self.assertTrue(agent.do("a session", agent.tint))
        self.assertEqual([r["expected_revision"] for r in sent], [0, 1])
        self.assertEqual(sent[1]["command"]["adjustments"], {"exposure": 0.5, "tint": 1.0})
        self.assertEqual(sent[1]["author"], "check")

    def test_a_move_between_two_photographs_is_no_failed_launch(self):
        path = self.dir / "result.json"
        self.assertFalse(smooth.only_between_photographs(path), "it ended before it wrote anything")
        for problem, fine in (("8 events found no photo target", True), ("only 2 frames carried input", False)):
            path.write_text(json.dumps({"summary": {"phases": [{"problems": [problem]}]}}), encoding="utf-8")
            self.assertEqual(smooth.only_between_photographs(path), fine)

    def test_a_history_that_slept_says_nothing(self):
        path = self.dir / "h.jsonl"

        def worked(what, arm, drags, before=0):
            lines = [{"do": "saved" if k == "saved" else "step", "by": {"kind": k}} for k in what.split()]
            path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
            return smooth.worked(path, before, arm, drags)

        self.assertTrue(worked("agent person agent saved person", "on", 2))
        self.assertFalse(worked("agent person agent saved person", "on", 3), "a drag was no step")
        self.assertFalse(worked("person person saved agent", "on", 2), "the agent came after the hand")
        self.assertFalse(worked("person agent person", "on", 2), "nothing was saved")
        self.assertTrue(worked("agent saved agent", "on", 0))
        self.assertFalse(worked("agent agent saved", "on", 0, before=2), "no step while it ran")
        self.assertTrue(worked("agent agent", "off", 2))
        self.assertTrue(worked("", "off", 0))
        self.assertFalse(worked("agent person", "off", 2))
        self.assertFalse(worked("agent saved", "off", 0))

    def test_the_made_histories_read(self):
        if PROGRAM is None:
            self.skipTest("name the program with --program")
        edits = self.dir / "photo.strehl-edits.json"
        (self.dir / "photo.tiff").write_bytes(b"photo")
        for lines in (10, 5000):
            path = smooth.a_history(PROGRAM, edits, lines)
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), lines)
            last = smooth.ask(PROGRAM, edits, "settings")["last"]
            smooth.an_agents_step(PROGRAM, edits, 3.0)
            now = smooth.ask(PROGRAM, edits, "settings")
            self.assertEqual((now["last"], now["settings"]["global"]["tint"]), (last + 1, 3.0))


if __name__ == "__main__":
    if "--program" in sys.argv:
        at = sys.argv.index("--program")
        PROGRAM = str(Path(sys.argv[at + 1]).resolve(strict=True))
        del sys.argv[at:at + 2]
    unittest.main()
