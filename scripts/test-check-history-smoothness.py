"""Controls for the smoothness script of the history file. Nothing here is a timing, and no desktop starts.

  python scripts/test-check-history-smoothness.py [--program strehl-history.exe]
"""
import contextlib
import importlib.util
import io
import json
import os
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

    def test_both_pairs_run_with_scratch_settings_and_a_working_history(self):
        """The whole script with a harness that is made up: its own results, and the lines that a desktop and
        an agent would have added. The numbers come from the harness's own summary of a made-up trace."""
        commands = []

        def pretend(command, **_):
            commands.append(command)
            out = Path(command[command.index("--out") + 1])
            out.mkdir()
            slow = 9.0 if smooth.ON in command else 4.0
            phases = harness.summarize(controls.trace(update_ms=slow))["phases"]
            (out / "result.json").write_text(json.dumps({"summary": {"phases": phases}}), encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)

        said = io.StringIO()
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.dir)}), \
                mock.patch.object(smooth, "a_history"), mock.patch.object(smooth, "Agent") as agent, \
                mock.patch.object(smooth, "worked", return_value=True), \
                mock.patch.object(subprocess, "run", pretend), contextlib.redirect_stdout(said):
            agent.return_value.error = None
            code = smooth.main(self.the_run() + ["--pairs", "2"])
        self.assertEqual(code, 1, "five milliseconds more are a regression")
        self.assertIn("5000 lines, scrub, frame_time p95, on minus off: median +5.00 ms", said.getvalue())
        self.assertEqual(len(commands), 2 * 2 * 2)
        for command in commands:
            for name in ("--capture-settings", "--output-dir"):
                self.assertIn(self.dir / "out", Path(command[command.index(name) + 1]).parents)
            harness_args = command[command.index("run"):]  # and the harness takes them
            with mock.patch.object(harness, "run", return_value=0) as run:
                harness.main(harness_args)
                run.assert_called_once()

    def test_the_hand_drags_a_slider_and_undoes(self):
        phases = smooth.input_script(False)["phases"]
        drags = [p for p in phases if p["kind"] == "scrub" and p.get("press")]
        self.assertEqual(len(drags), smooth.DRAGS)
        for one, next_one in zip(drags, drags[1:]):
            self.assertNotEqual(one["passes"] % 2, next_one["passes"] % 2, "it ends where the last one did")
        self.assertGreaterEqual(next(p["steps"] for p in phases if p["kind"] == "undo"), smooth.DRAGS)
        self.assertEqual({p["kind"] for p in smooth.input_script(True)["phases"]}, {"pan"})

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
