"""A restoration handed in by STREHL_RESTORE_FROM: a run counts only where the engine says that it took that very file, and all that
it says of it is shown. The program here is made up. Run: python scripts/test-bench-given.py
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TEMP = tempfile.TemporaryDirectory(prefix='bench-given-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
for name in ('BENCH_LOCKS', 'BENCH_HOME', 'BENCH_LANE', 'BENCH_SHELF', 'BENCH_NEED_GB'):
    os.environ.pop(name, None)
os.environ['BENCH_STORE'] = TEMP.name
import bench                                                                                       # noqa: E402
from bench import given, pace, render                                                                     # noqa: E402

SWITCH = 'STREHL_RESTORE_FROM'
# It says what it took as the engine does. Where a file `old` lies beside it, it passes over the switch as an old one does; `other`:
# it took what lay there before.
ENGINE = r'''
import hashlib, os, pathlib, sys
here, words = pathlib.Path(__file__).resolve().parent, sys.argv[1:]
if '--linear-master' in words:
    pathlib.Path(words[words.index('--linear-master') + 1]).write_bytes(b'a master')
named = os.environ.get('STREHL_RESTORE_FROM') or next((w.partition('=')[2] for w in words if w.startswith('STREHL_RESTORE_FROM=')), None)
if '--recipe' in words:
    import tomllib
    named = tomllib.loads(pathlib.Path(words[words.index('--recipe') + 1]).read_text())['merge'].get('restore_from')
if named and not (here / 'old').exists() and '--recipe-check' not in words:
    sha = hashlib.sha256(b'another' if (here / 'other').exists() else pathlib.Path(named).read_bytes()).hexdigest()
    print('optical restore : taken from a file (STREHL_RESTORE_FROM), sha256 %s: a render' % sha)
    print('optical restore : ON, with the kernels of %s (STREHL_RESTORE_FROM, sha256 %s;\n                  radius 4, 4 and 4 px); nothing measured here' % (named, sha))
print('the merge       : done')
'''


class Given(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='g-', dir=TEMP.name, ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.engine, self.shots = self.root / 'engine', self.root / 'shots'
        self.engine.mkdir(), self.shots.mkdir()
        (self.shots / 'made-0.ARW').write_bytes(b'a shot')
        (self.engine / 'engine.py').write_text(ENGINE, 'utf-8')
        self.program = self.engine / ('strehl.cmd' if os.name == 'nt' else 'strehl')
        self.program.write_text(f'@"{sys.executable}" -B "%~dp0engine.py" %*\r\n' if os.name == 'nt' else
                                f'#!/bin/sh\nexec "{sys.executable}" -B "$(dirname "$0")/engine.py" "$@"\n')
        self.program.chmod(0o755)
        self.file = self.root / 'given.json'
        self.file.write_text('{"kernels": 3}')
        self.sha = hashlib.sha256(self.file.read_bytes()).hexdigest()
        for patch in (mock.patch.dict(os.environ, {'BENCH_HOME': str(self.root / 'home'), 'LOCALAPPDATA': str(self.root)}),
                      mock.patch.object(pace, 'available', lambda: 64.), mock.patch.object(render, 'available', lambda: 64.),
                      mock.patch.object(pace, 'room', lambda: (200., 200.)), mock.patch.object(pace, 'guard', lambda root: None)):
            patch.start()
            self.addCleanup(patch.stop)

    def heard(self, do):
        """(what it gave or the words of its error, what was printed)"""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                got = do()
            except RuntimeError as why:
                got = str(why)
        return got, out.getvalue()

    def ways(self):
        """The bench's three roads to an engine: its own calls, by the environment and by --set; and a whole render, by hand."""
        env = os.environ | {SWITCH: str(self.file)}
        yield 'fill', lambda: bench._run([self.program, 'stack', self.shots], env, self.root / 'log.txt')
        yield 'finish', lambda: bench._run([self.program, 'window', 'w', '--set', f'{SWITCH}={self.file}'], dict(os.environ), self.root / 'log.txt')
        yield 'run', lambda: render.run('a job', 1, [self.program, 'stack', self.shots], env={SWITCH: str(self.file)})['stopped']

    def test_an_engine_that_does_not_say_that_it_took_the_file_is_refused(self):
        for mark, says in (('old', 'did not say that it took it'), ('other', 'took another content')):
            (self.engine / mark).write_text('')
            for name, do in self.ways():
                with self.subTest(mark, way=name):
                    self.assertIn(says, self.heard(do)[0])
            (self.engine / mark).unlink()

    def test_all_that_it_says_of_the_restoration_is_shown(self):
        for name, do in self.ways():
            with self.subTest(way=name):
                got, shown = self.heard(do)
                self.assertNotIn(SWITCH + ' names', got)
                self.assertIn(f'the engine says optical restore : taken from a file ({SWITCH}), sha256 {self.sha}', shown)
                self.assertIn(f'the kernels of {self.file} ({SWITCH}, sha256 {self.sha}; radius 4, 4 and 4 px); nothing measured', shown)

    def test_the_name_of_a_program_does_not_let_it_off(self):
        """`render.run`, by the switch in its environment and by --set; an engine kept under a name of somebody's own."""
        other = self.program.with_name(self.program.name.replace('strehl', 'mine-of-december'))
        other.write_bytes(self.program.read_bytes())
        other.chmod(0o755)
        (self.engine / 'old').write_text('')
        for more in ({'env': {SWITCH: str(self.file)}}, {'words': ['--set', f'{SWITCH}={self.file}']}):
            more = dict(more)
            words = more.pop('words', [])
            with self.subTest(by=words[:1] or 'env'):
                ask = lambda: render.run('a job', 1, [other, 'stack', self.shots, *words], **more)['stopped']
                (self.engine / 'old').write_text('')
                self.assertIn('did not say that it took it', self.heard(ask)[0])
                (self.engine / 'old').unlink()
                self.assertEqual(self.heard(ask)[0], '')

    def test_a_note_in_a_recipe_is_no_switch(self):
        """A debt or a reason that bears the switch's word, in a recipe that does not set it: the render is sound."""
        recipe = self.root / 'noted.toml'
        recipe.write_text('[engine]\narguments = []\n[merge]\npits = "two-reads"\n[merge.why]\nrestore_from = "tried, and left out"\n'
                          '[owed]\nrestore_from = "the owner\'s look"\n')
        r, shown = self.heard(lambda: render.fold(self.shots, recipe, self.program))
        self.assertEqual((bool(r['master']), r['stopped']), (True, ''), shown)
        for table in ('[merge]\nrestore_from', '[merge]\nSTREHL_RESTORE_FROM', '[engine.settings]\nrestore_from'):
            asked = given.asked(tomllib.loads(f'{table} = {json.dumps(str(self.file))}'))
            self.assertEqual(asked, (self.file, self.sha), table)

    def test_a_job_without_the_switch_is_asked_for_nothing(self):
        (self.engine / 'old').write_text('')
        said, shown = self.heard(lambda: bench._run([self.program, 'stack', self.shots], dict(os.environ), self.root / 'log.txt'))
        self.assertIn('the merge', said)
        self.assertNotIn('restore', shown)
        self.assertEqual(render.run('plain', 1, [self.program, 'stack', self.shots])['stopped'], '')

    def test_a_whole_render_of_an_older_engine_is_kept_as_one_that_failed(self):
        recipe = self.root / 'r.toml'
        recipe.write_text(f'[engine]\narguments = []\n[merge]\nrestore_from = {json.dumps(str(self.file))}\n')
        for more in ({'switches': {SWITCH: str(self.file)}}, {'recipe': recipe}):
            with self.subTest(by=list(more)[0]):
                fold = lambda: render.fold(self.shots, program=self.program, **more)
                (self.engine / 'old').write_text('')
                r, shown = self.heard(fold)
                self.assertIsNone(r['master'], shown)
                self.assertIn('did not say that it took it', r['stopped'])
                self.assertIn('.failed-', r['folder'])
                (self.engine / 'old').unlink()
                r, shown = self.heard(fold)
                self.assertEqual((bool(r['master']), r['stopped'], r['again']), (True, '', True), shown)
                self.assertIn('the engine says optical restore : ON', shown)
                if 'switches' in more:                          # by hand the bench writes the record, over the engine's
                    made = tomllib.loads(Path(r['folder'], 'master.tiff.made.toml').read_text('utf-8'))
                    self.assertEqual(made['restoration_sha256'], self.sha)


if __name__ == '__main__':
    unittest.main()
