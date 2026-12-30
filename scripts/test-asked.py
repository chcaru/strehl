"""The two commands of scripts/asked.py: which kept question a new way of asking takes, and what people asked. No program, no card, no photograph.

    python scripts/test-asked.py
"""
import contextlib
import io
import itertools
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bench                                                    # noqa: E402, F401
from bench import gathered as G, taken as T                     # noqa: E402

ROOT = T.ROOT
SETS = (ROOT / T.SETS / 'build-set.txt').is_file()
TEMP = os.environ.get('STREHL_TEST_TMP')

# It runs what stands after it, and then says how much memory that program held at the most, and for how long it ran.
PEAK = '''
import sys, time, psutil
sys.path.insert(0, sys.argv[1])
import bench
from bench import taken as T
{more}
t = time.time()
code = T.main(sys.argv[2:])
m = psutil.Process().memory_info()
print('PEAK', getattr(m, 'peak_pagefile', m.rss) / 2 ** 30, time.time() - t)
sys.exit(code)
'''
# The form that ran away on its first long table: every search that was made was kept, each with a table of all ways by all words.
KEEPS_ALL = '''
import numpy as np
once, kept = T.Lines._make, []
def keeps(self, *what):
    kept.append((once(self, *what), np.ones((len(self.whole.ways) if 'whole' in vars(self) else 1, 2300), np.float32)))
    return kept[-1][0]
T.Lines._make = keeps
'''


WATCHED = {'on': False, 'files': set()}


def _seen(event, args):
    """Every file that Python opens to write in it, and every folder that it makes, wherever that is: a third file cannot hide in a place that
    no test lists."""
    if not WATCHED['on']:
        return
    if event == 'open' and isinstance(args[0], (str, os.PathLike)):
        writes = args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND) if args[1] is None else set(args[1]) & set('wax+')
        if writes and '__pycache__' not in str(args[0]):
            WATCHED['files'].add(os.path.realpath(args[0]))
    elif event in ('os.mkdir', 'os.rename', 'os.link', 'os.symlink'):
        WATCHED['files'].add(os.path.realpath(args[1 if event != 'os.mkdir' else 0]))


sys.addaudithook(_seen)


def lay(folder):
    """A copy of what the search is made of, in `folder`."""
    for name in T.WANTED:
        here, there = ROOT / name, folder / name
        if here.is_dir():
            shutil.copytree(here, there, ignore=shutil.ignore_patterns('__pycache__'))
        elif here.is_file():
            there.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(here, there)
    return folder


class Taken(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.t = cls.enterClassContext(tempfile.TemporaryDirectory(dir=TEMP, ignore_cleanup_errors=True))
        cls.base, cls.lane = lay(pathlib.Path(cls.t, 'base')), lay(pathlib.Path(cls.t, 'lane'))

    def plant(self, file, old, new):
        """Lay something in at one place of the lane's tree, for this test alone. Gives back the number of its line."""
        f = self.lane / 'scripts/bench' / file
        text = f.read_text(encoding='utf-8')
        self.assertIn(old, text)
        self.addCleanup(f.write_text, text, encoding='utf-8')
        text = text.replace(old, new, 1)
        f.write_text(text, encoding='utf-8')
        return text[:text.index(new)].count('\n')

    def ask(self):
        out, lost = T.compare(self.lane, str(self.base))
        return '\n'.join(out), lost

    def test_a_planted_way_that_steals_is_named_with_its_line_and_its_question(self):
        at = self.plant('asked.txt', '[disk]\n', '[disk]\ndid the noise go up again\n') + 2
        text, lost = self.ask()
        self.assertGreaterEqual(lost, 1, text)
        part = text.partition('LOST')[2]
        self.assertIn('"did the noise go up"\n      right: noise_in. It had noise_in, and has disk', part)
        self.assertIn(f'taken by asked.txt:{at}, a way of asking for disk: "did the noise go up again"', part)
        self.assertRegex(part, 'Narrower it would have taken nothing|does the taking|No wording that was tried')
        self.assertIn(T.SETTLED, text)                                                 # a 1 is a list to work through, here and on the page
        page = dict(sys.modules['bench.help'].TAKEN[1:])
        self.assertIn(T.SETTLED, page['What a 1 means'])
        self.assertIn('the 1 stays', page['What a 1 means'])
        self.assertIn('by the number of your lines alone ends with 0', page['How it ends'])
        self.assertNotIn('A tie:', part.partition('"did the noise go up"')[2].partition('taken by')[0])

    def test_nothing_new_loses_nothing(self):
        text, lost = self.ask()
        self.assertEqual(lost, 0)
        self.assertIn('None lost.', text)
        self.assertNotIn(T.SETTLED, text)
        self.assertIn('New here: no words.', text)
        self.assertNotIn('taken by', text)

    def test_a_phrase_of_a_page_and_a_line_of_same_words_are_named_too(self):
        at = self.plant('mix.py', 'Asked as: ', 'Asked as: is my version noisier, is it noisier in my version, did the noise go up, ') + 1
        text, lost = self.ask()
        self.assertGreaterEqual(lost, 1, text)
        self.assertRegex(text, rf'mix\.py:{at}, a phrase of the page of mix: "[a-z ]*nois')
        self.doCleanups()
        lines = T.Lines(*self.trees(same='noise price printer crumb veil bread\n'))
        self.assertEqual([kind for kind, *_ in lines.all], ['group'])
        self.assertIn('same-words.txt:1, words that count as the same: "noise price printer', lines.said(lines.all[0]))

    def trees(self, asked='', same='', cards=()):
        """Two sides without a program between them: the kept words, and the same with something laid in."""
        class Side:
            pass
        old, new = Side(), Side()
        for side in (old, new):
            side.cards = [(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in sys.modules['bench.help']._cards() if kind != 'word']
            side.asked = (ROOT / 'scripts/bench/asked.txt').read_text(encoding='utf-8')
            side.same = (ROOT / 'scripts/bench/same-words.txt').read_text(encoding='utf-8')
            side.code, side.folder = '', ROOT
        new.asked, new.same, new.cards = asked or new.asked, same + new.same, [*new.cards, *cards]
        return old, new

    def test_without_all_its_new_lines_a_lane_is_the_tree_before(self):
        text = (ROOT / 'scripts/bench/asked.txt').read_text(encoding='utf-8')
        old, new = self.trees(asked=text.replace('[disk]\n', '[brandnew]\nboil the egg\nfry the egg\n\n[disk]\nmend the kettle\n', 1),
                              cards=[('brandnew', 'Boils eggs, breakfast please', 'kettle')])
        lines = T.Lines(old, new)
        self.assertEqual(sorted({kind for kind, *_ in lines.all}), ['phrase', 'print', 'way'])
        before, after = T.Asked(old.cards, old.asked, old.same), lines.without(lines.all)
        self.assertEqual(set(before.names), set(after.names))
        for question in ('take a crumb off an eye', 'boil the egg', 'is the disk full'):
            for (a, x), (b, y) in zip(before.ask(question), after.ask(question)):
                self.assertAlmostEqual(a, b)
        self.assertEqual(lines.without().ask('boil the egg')[0][1], 'brandnew')

    def test_a_way_that_was_taken_out_can_be_what_loses(self):
        text = (ROOT / 'scripts/bench/asked.txt').read_text(encoding='utf-8')
        old, new = self.trees(asked=text)
        old.asked = text.replace('[disk]\n', '[disk]\nboil the egg in the kettle\n', 1)
        lines = T.Lines(old, new)
        self.assertEqual(lines.all, [('gone way', 'disk', 'boil the egg in the kettle')])
        came = lambda asker: asker.ask('boil the egg')[0][1] == 'disk'
        self.assertFalse(came(lines.without()))
        self.assertEqual(T.culprits(lines, 'boil the egg', ['disk'], came), lines.all)
        self.assertRegex(lines.said(lines.all[0]), r'asked\.txt:\d+ of the tree before, .* was taken out')

    # ---- how sure an answer is: what the lane's words did, and what the mere number of its lines

    GLOW, SHOT, JOIN = "there's a glowing edge all around the antenna", 'sharpest single shot beside the picture', 'two good halves, how do I join them'

    @staticmethod
    def elsewhere(blocks):
        """So many calls that are asked for in words that nobody has."""
        word = (T._strange(k) for k in itertools.count(20_000))
        return ''.join('\n'.join([f'[{next(word)}]', *(' '.join(next(word) for _ in range(5)) for _ in range(12)), '', '']) for _ in range(blocks))

    def part(self, text, question):
        """What is said of one question, wherever it stands."""
        self.assertIn(f'\n  "{question}"\n', text)
        return re.split(r'\n(?=  "|\n)', text.partition(f'\n  "{question}"\n')[2])[0]

    def test_a_wrong_name_that_a_lanes_words_make_sure_holds_the_lane(self):
        at = self.plant('asked.txt', '[outline]\n', '[outline]\nthe edge glows\na glowing edge around the wing\n') + 2
        text, held = self.ask()
        self.assertRegex(text, r'SURE AND WRONG NOW, and not before: \d, and [1-9] of them holds? you\.')
        said = self.part(text, self.GLOW)
        self.assertRegex(said, 'right: window fold foreign. First stands outline, for 0\\.\\d+ likely; before, outline for 0\\.\\d+')
        self.assertIn('by your own words', said)
        self.assertNotIn('by their number', said)
        self.assertRegex(said, rf'by asked\.txt:({at}|{at + 1}|{at + 2}), a way of asking for outline')
        self.assertNotIn('holds nobody', said)
        self.assertGreaterEqual(held, 1)

    def test_calls_in_words_that_nobody_has_move_answers_and_hold_nobody(self):
        self.plant('asked.txt', '[help]\n', self.elsewhere(20) + '[help]\n')
        text, held = self.ask()
        said = self.part(text, self.SHOT)
        self.assertIn('by the number of the lines alone.', said)
        self.assertIn('told, and it holds nobody', said)
        self.assertRegex(text, r'LOST: (\d+)\.\n\1 of them by the mere number of your lines')
        self.assertEqual(held, 0, text)

    def test_the_number_is_no_excuse_for_a_lane_that_pushes_too(self):
        self.plant('asked.txt', '[help]\n', self.elsewhere(30) + '[help]\n')
        self.plant('asked.txt', '[through]\n', '[through]\nthe sharpest shot\n')
        text, held = self.ask()
        said = self.part(text, self.SHOT)                       # nonsense takes it over the line too, and the words do it by far
        self.assertGreater(float(said.partition(' with as many')[0].split()[-1]), 0.5)
        self.assertRegex(said, r'\+0\.0\d+ of that way by their number, \+0\.[1-9]\d+ by your own words')
        self.assertNotIn('holds nobody', said)
        self.assertGreaterEqual(held, 1)

    def test_a_lane_that_only_takes_words_out_is_held_by_what_it_took(self):
        text = (self.lane / 'scripts/bench/asked.txt').read_text(encoding='utf-8')
        whole = text[text.index('[mix]\n'):].partition('\n[')[0]
        self.plant('asked.txt', whole, '\n'.join(w for w in whole.splitlines() if not w.startswith('join two merges')))
        text, held = self.ask()
        self.assertRegex(text, r'NO LONGER SURE, and right: \d, and [1-9] of them holds? you\.')
        said = self.part(text, self.JOIN)
        self.assertIn('by your own words alone.', said)
        self.assertIn('that was taken out: "join two merges', said)
        self.assertGreaterEqual(held, 1)

    def test_a_small_step_over_the_line_is_told_and_holds_nobody(self):
        """The same answers, held for a little under one half before and a little over it now, or by far."""
        for step, holds in ((0.002, False), (0.15, True)):
            self.assertEqual(T.pushes(0.499, 0.499, 0.499 + step)[1] >= T.FELL, holds)
        self.assertEqual([round(x, 6) for x in T.pushes(0.5, 0.45, 0.3)], [0.05, 0.15])        # down by the number and by the words
        self.assertEqual([round(x, 6) for x in T.pushes(0.48, 0.51, 0.505)], [0.03, -0.005])   # and the words may pull back

    def test_a_fair_new_block_is_held_by_no_voice_and_ways_near_kept_questions_are_told(self):
        """It can still lose a tie, where a thousandth decides, and nothing but ties. How many lie so changes with the bench: it was two, then three."""
        ways = ('move my knight to e5', 'castle on the queenside', 'who plays white', 'checkmate in three moves', 'the rook takes the bishop', 'offer a draw to my opponent', 'a chess opening for beginners',
                'puzzle with two pawns and a king', 'set up the chessboard', 'my opponent resigned', 'play a game of chess with me', 'the clock ran out for black')
        self.plant('asked.txt', '[help]\n', '[- chess]\nsay: The bench plays no chess.\n' + '\n'.join(ways) + '\n\n[help]\n')
        self.plant('asked.txt', '[mix]\n', '[mix]\ntwo good halves, how can I join them\n')
        text, held = self.ask()
        self.assertNotRegex(text, r'and [1-9]\d* of them holds? you')
        self.assertEqual(held, int(text.partition('\nLOST:')[2].partition('.')[0] or 0))
        lost = text.partition('\nLOST:')[2].partition('\nA LIST TO WORK THROUGH')[0]
        self.assertEqual(lost.count('      A tie: no name moved by a hundredth.'), held, text)
        near = text.partition('New lines close to a kept question of their own call: 1.')[2]
        self.assertIn(f'lies near "{self.JOIN}"', near)

    def test_what_crept_since_the_weights_were_fitted_is_told_and_holds_nobody(self):
        self.assertTrue((ROOT / T.CHANCES).is_file())
        asker = T.Lines(*self.trees()).without()
        right = {q: r for rows in T.kept(ROOT).values() for q, r in rows}
        with tempfile.TemporaryDirectory(dir=TEMP) as t:
            f = pathlib.Path(t) / T.CHANCES
            f.parent.mkdir(parents=True)
            rows = [f'{T._chance(asker, q, r):.3f} | {q}' for q, r in right.items()]
            f.write_text('# a word\n' + '\n'.join(rows), encoding='utf-8')
            self.assertEqual(T.crept(t, asker, right), [])
            f.write_text('\n'.join([f'{float(rows[0][:5]) - 0.2:.3f}{rows[0][5:]}', *rows[1:]]), encoding='utf-8')
            self.assertEqual([q for q, *_ in T.crept(t, asker, right)], [rows[0][8:]])
        self.assertEqual(T.crept(self.t, asker, right), [], 'a tree without the file')

    def test_the_words_of_the_control_are_nobodys(self):
        words = [T._strange(k) for k in range(5000)]
        self.assertEqual(len(set(words)), 5000)
        asker = T.Lines(*self.trees()).without()
        for w in words[:300]:
            self.assertEqual(T.words(w), [w])
            self.assertNotIn(w, asker.known)
            self.assertEqual(asker.meant(w), (w, 1))
        old, new = self.trees(asked=(ROOT / 'scripts/bench/asked.txt').read_text(encoding='utf-8').replace('[disk]\n', '[disk]\nis the kettle on the stove\n', 1),
                              cards=[('brandnew', 'Boils eggs, breakfast please', 'kettle')])
        control = T.Lines(old, new).foreign
        self.assertEqual((len(control.names), len(control.ways)), (len(T.Lines(old, new).without().names), len(T.Lines(old, new).without().ways)))
        self.assertFalse({'boil', 'kettl', 'brandnew'} & {w for w in control.known if control.spelt[control.known[w]]} - set(T.Asked(old.cards, old.asked, old.same).known))
        laid = [way for name, way in control.ways if name == 'disk' and 'zq' in way]
        self.assertRegex(laid[0], r'^zq\w+( zq\w+){5}$')

    def run_it(self, *given, more='', gb=None):
        env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
        code = PEAK.replace('{more}', more + (f'\nT.ROOM_GB = {gb}' if gb else ''))
        done = subprocess.run([sys.executable, '-c', code, str(ROOT / 'scripts'), *given], capture_output=True, text=True, encoding='utf-8', env=env, timeout=1200)
        peak = [line.split()[1:] for line in done.stdout.splitlines() if line.startswith('PEAK')]
        return done, *(map(float, peak[0]) if peak else (None, None))

    def test_the_command_ends_as_it_says(self):
        both = '--tree', str(self.lane), '--against', str(self.base)
        self.assertEqual(self.run_it(*both)[0].returncode, 0)
        self.plant('asked.txt', '[disk]\n', '[disk]\ndid the noise go up again\n')
        done = self.run_it(*both)[0]
        self.assertEqual(done.returncode, 1, done.stderr)
        done = self.run_it('--tree', str(self.lane), '--against', 'no-such-commit')[0]
        self.assertEqual(done.returncode, 2)
        self.assertIn('taken: git knows no no-such-commit', done.stderr)

    # ---- what other test sets ask. At the first freeze of this search two such questions were lost, and the check had not said a word.

    def test_a_question_that_only_another_test_set_holds_is_named_with_that_set(self):
        planted = 'boil the kettle on the stove | first:compose | test-made-up\n'
        for side in (self.base, self.lane):
            f = side / T.held.LIST
            text = f.read_text(encoding='utf-8')
            self.addCleanup(f.write_text, text, encoding='utf-8')
            f.write_text(text + planted, encoding='utf-8')
            ways = side / 'scripts/bench/asked.txt'
            was = ways.read_text(encoding='utf-8')
            self.addCleanup(ways.write_text, was, encoding='utf-8')
            ways.write_text(was.replace('[compose]\n', '[compose]\nboil a kettle on a stove\n', 1), encoding='utf-8')
        text, lost = self.ask()
        self.assertEqual(lost, 0, text)
        at = self.plant('asked.txt', '[disk]\n', '[disk]\nboil the kettle on the stove\n') + 2
        text, lost = self.ask()
        self.assertEqual(lost, 1, text)
        self.assertIn(T.SETTLED, text)                      # whatever makes it a 1, the list is there
        self.assertIn('"boil the kettle on the stove"\n      asked by scripts/test-made-up.py, which wants first:compose in the answer. It named compose', text)
        self.assertIn(f'taken by asked.txt:{at}, a way of asking for disk: "boil the kettle on the stove"', text)

    def test_a_question_of_a_test_that_stands_on_no_list_is_no_silent_pass(self):
        f = self.lane / 'scripts/test-made-up.py'
        self.addCleanup(f.unlink)
        f.write_text('''import bench
ASKED = {'cover': ('wipe the crumbs away', 'polish the wing')}
def said(words):
    return bench.help(words)
def test_one():
    for name, some in ASKED.items():
        for words in some:
            said(words)
    for words, name in (('sweep the floor here', 'a text that no one asks'),):
        said(words)
    bench.help('look')
''', encoding='utf-8')
        text, lost = self.ask()
        self.assertEqual(lost, 3, text)
        self.assertIn('NOT LOOKED AT: 3.', text)
        for line, words in ((2, 'wipe the crumbs away'), (2, 'polish the wing'), (9, 'sweep the floor here')):
            self.assertIn(f'scripts/test-made-up.py:{line}  "{words}"', text)

    def test_every_question_of_every_test_set_stands_on_a_list_and_is_answered_as_it_must(self):
        rows = T.held.rows(ROOT)
        self.assertEqual(len({q for q, *_ in rows}), len(rows))
        sets = {f.stem for f in (ROOT / 'scripts').glob('test-*.py')}
        with tempfile.TemporaryDirectory(dir=TEMP) as store, mock.patch.dict(os.environ, BENCH_STORE=store):
            for question, names, who in rows:
                with self.subTest(question):
                    self.assertIn(who, sets)
                    if any(n.startswith('shelf:') for n in names) and not (ROOT / 'shelf/index.txt').is_file():
                        continue
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        bench.help(question)
                    self.assertEqual(T.held.missing(names, out.getvalue()), [], out.getvalue())
        known = [q for some in T.kept(ROOT).values() for q, _ in some] + [q for q, *_ in rows]
        self.assertEqual(T.held.strays(ROOT, known, sys.modules['bench.help'].CALLS | sys.modules['bench.help'].HISTORY | {'film': 0}), [])

    def test_what_an_answer_must_hold(self):
        text = 'Nearest to "x":\n\n  cover (a call): It.\n  lost (a call): It.\n\n  star-chart is near'
        for names, lacks in ((['lost'], []), (['first:lost'], ['first:lost']), (['first:cover', 'lost'], []), (['fold'], ['fold']), (['none'], ['none']),
                             (['shelf:star-chart'], []), (['shelf:star'], ['shelf:star']), (['python'], ['python'])):
            self.assertEqual(T.held.missing(names, text), lacks)
        self.assertEqual(T.held.missing(['none'], 'Nothing here fits "x"'), [])
        self.assertEqual(T.held.missing(['python'], 'WHAT TO INSTALL FOR'), [])

    # ---- what it may cost. On the first long table it took 56 GB and was still going.

    def long(self, times=1):
        """The base without every eighth way of asking, so that those are new in the lane; and the lane's file `times` as long."""
        f = self.base / 'scripts/bench/asked.txt'
        text = f.read_text(encoding='utf-8')
        self.addCleanup(f.write_text, text, encoding='utf-8')
        out, many = [], {}
        for k, line in enumerate(text.splitlines()):
            way = bool(line) and line[0] not in '[#' and not line.startswith('say: ')
            for n in range(times if way else 1):
                said = line if not n else ' '.join(w if (k + j + n) % 3 else f'{w}{"abcdefghij"[n]}q' for j, w in enumerate(line.split()))
                out.append((said, way and (k + n) % 8 == 0))
        f.write_text('\n'.join(line for line, new in out if not new), encoding='utf-8')
        if times > 1:
            self.plant('asked.txt', text, '\n'.join(line for line, _ in out))
        return sum(new for _, new in out)

    def test_a_form_that_keeps_what_it_makes_is_stopped_in_words(self):
        self.long()
        done, peak, _ = self.run_it('--tree', str(self.lane), '--against', str(self.base), more=KEEPS_ALL, gb=1)
        self.assertEqual(done.returncode, 2, done.stdout[-800:] + done.stderr[-800:])
        self.assertIn('taken: stopped, for it may take 1 GB of memory and no more', done.stderr)
        self.assertNotIn('Traceback', done.stderr)
        self.assertLess(peak, 1.1)

    def test_a_long_table_stays_within_its_bounds(self):
        new = self.long()
        self.assertGreater(new, 400)
        done, peak, took = self.run_it('--tree', str(self.lane), '--against', str(self.base))
        print(f'{new} new ways: {peak:.2f} GB at the most, {took:.0f} s', file=sys.stderr)
        self.assertIn(done.returncode, (0, 1), done.stderr)
        self.assertLess(peak, 0.6)
        self.assertLess(took, 300)

    def test_a_table_ten_times_as_long_stays_within_its_bounds(self):
        new = self.long(10)
        self.assertGreater(new, 4000)
        done, peak, took = self.run_it('--tree', str(self.lane), '--against', str(self.base))
        print(f'{new} new ways of ten times as many: {peak:.2f} GB at the most, {took:.0f} s', file=sys.stderr)
        self.assertIn(done.returncode, (0, 1), done.stderr[-800:])
        self.assertLess(peak, T.ROOM_GB)
        self.assertLess(took, 900)

    def test_the_other_tree_gets_nothing_of_the_caller(self):
        """Its code runs, so it says itself what it was given: four folders that are one empty one of its own, and no BENCH_ of anybody."""
        said, own = pathlib.Path(self.t, 'given.json'), {n: f'C:/of-the-caller/{n}' for n in (
            'BENCH_STORE', 'BENCH_PROGRAM', 'BENCH_SHELF', 'BENCH_LOCKS', 'BENCH_HOME', 'BENCH_KEPT', 'BENCH_HISTORY', 'BENCH_OF_A_LATER_DAY')}
        self.plant('asked.py', 'import functools\n', 'import functools\nimport json as j, os as o\n'
                   f"j.dump([dict(o.environ), o.listdir(o.environ['LOCALAPPDATA'])], open({str(said)!r}, 'w'))\n")
        with mock.patch.dict(os.environ, own | dict.fromkeys(('LOCALAPPDATA', 'APPDATA'), str(self.t))):
            T.Tree(self.lane, ['take a crumb off the eye'])
        given, there = json.loads(said.read_text())
        self.assertEqual([n for n in given if n.upper().startswith('BENCH_')], [])
        apart = {given[n] for n in ('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP')}
        self.assertEqual((len(apart), there), (1, []))
        self.assertNotIn(os.path.realpath(self.t), {os.path.realpath(a) for a in apart})
        self.assertFalse(os.path.exists(apart.pop()), 'it goes again')

    def test_a_tree_that_needs_too_much_is_told_in_words(self):
        """The other program may be the one that meets the bound. Then that is what is said, and not that its bench does not start."""
        for said in ('  File "x"\nMemoryError\n', '  File "x"\nnumpy._core._exceptions._ArrayMemoryError: Unable to allocate 1. GiB\n'):
            with mock.patch.object(T.subprocess, 'run', return_value=mock.Mock(returncode=1, stderr='Traceback (most recent call last):\n' + said)), \
                    self.assertRaises(MemoryError) as why:
                T.Tree(self.lane, [])
            self.assertNotIn('File', str(why.exception))

    def test_after_so_many_searches_it_says_that_it_looked_no_further(self):
        self.plant('asked.txt', '[disk]\n', '[disk]\ndid the noise go up again\n')
        with mock.patch.object(T, 'BUILDS', 1):
            text, lost = self.ask()
        self.assertGreaterEqual(lost, 1)
        self.assertIn('its line was not looked for', text)


PATHS = (                                                       # (what somebody typed, what must not be in the file)
    (r'why is D:\Shots\blue beetle 3\IMG_0231.ARW so soft', ('Shots', 'blue', 'beetle', '0231')),
    ('open /home/somebody/shots/weevil-2 please', ('somebody', 'weevil')),
    ('what is in ../finals/green today', ('finals', 'green')),
    ('look at 2031-04-05_weevil at the eye', ('2031', 'weevil')),
    ('the render of weevil-two-b is soft', ('weevil-two',)),
    ('is GreenWeevil04 finished', ('GreenWeevil',)),
    ('take a crumb off "my green weevil" now', ('green', 'weevil')),
    ("list the folder called summer beetles", ('summer', 'beetles')),
    (r'\\server\share\jewel is slow to open', ('server', 'share', 'jewel')),
    ('copy file:///c:/finals/one.tif to the page', ('finals', 'one.tif')),
    ('develop master_final.tiff again', ('master_final',)),
    ('render Zygopteris with the switch', ('Zygopteris',)),
    ('compare $HOME/x and %TEMP%', ('HOME', 'TEMP')),
    ('open C: beetles jewel', ('jewel',)),
    ('merge ~/jewel again', ('jewel',)),
    ('develop shots.of.june please', ('june',)),
    ('is 20310405 merged yet', ('20310405',)),
    ('show the stack named jewel box', ('jewel', 'box')),
    ('is \u201cthe jewel\u201d sharp at the eye', ('jewel',)),
    ('take the JEWELBOX and develop it', ('JEWELBOX',)),
    ('what is in the folder green june', ('green', 'june')),
    ('show me the one called beetle dust', ('beetle', 'dust')),
    ('GreenWeevil looks soft', ('GreenWeevil',)),
    ('JEWELBOX looks soft', ('JEWELBOX',)),
    ('sharpen the wings of Zygopteris now', ('Zygopteris',)),
    ('which shot of the jewel folder is sharp', ('jewel',)),
    ('is the jewelbox stack merged', ('jewelbox',)),
    ('one\nD:\\a\\jewel', ('jewel',)),
)


class Gathered(unittest.TestCase):

    def setUp(self):
        self.t = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory(dir=TEMP, ignore_cleanup_errors=True)))
        self.store = self.t / 'store'
        self.store.mkdir()
        self.enterContext(mock.patch.dict(os.environ, BENCH_STORE=str(self.store)))
        os.environ.pop('BENCH_ASKED_LOG', None)

    def files(self):
        return sorted(str(p.relative_to(self.t)) for p in self.t.rglob('*') if p.is_file())

    def lines(self):
        return (self.store / G.FILE).read_text(encoding='utf-8').splitlines()

    def search(self, words):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            bench.help(words)
        return out.getvalue(), err.getvalue()

    def test_a_question_is_one_line_with_the_names_and_the_day(self):
        self.search('take a crumb\noff the eye')
        self.assertEqual(self.files(), [os.path.join('store', G.FILE)])
        self.assertRegex(self.lines()[0], r'^\d{4}-\d\d-\d\d \| take a crumb off the eye \| (sure|doubt) \| cover( \w+)*$')
        self.assertNotRegex(self.lines()[0], r'\d\d:\d\d')

    def test_no_path_and_no_name_of_a_folder_is_written(self):
        for typed, never in PATHS:
            with self.subTest(typed):
                (self.store / G.FILE).unlink(missing_ok=True)
                G.note(typed, 'sure', ['look'])
                there = '\n'.join(self.lines()) if (self.store / G.FILE).is_file() else ''
                for word in never:
                    self.assertNotIn(word.lower(), there.lower())
                self.assertEqual(len(there.splitlines()), len([l for l in there.splitlines() if l.count(' | ') == 3]))

    def test_the_name_of_a_photograph_of_this_store_is_left_out(self):
        (self.store / 'photographs/jewelbox').mkdir(parents=True)
        self.assertNotIn('jewelbox', G.clean('look for jewelbox at the eye'))
        self.assertEqual(G.clean('is it sharp at the eye'), 'is it sharp at the eye')

    def test_what_is_no_name_stays(self):
        for typed in ('is the left eye sharp?', "why isn't the wing darker", 'show 3 versions side by side', 'a 300px crop', 'one and/or the other',
                      'does the merge use planes 116 to 168', 'print it on A3', 'what does the RAW say'):
            self.assertEqual(G.clean(typed), typed)

    def test_nothing_found_is_written_down_clean_as_well(self):
        self.search(r'zymurgy at D:\jewel\one')
        text = (self.store / 'help-found-nothing.txt').read_text(encoding='utf-8')
        self.assertNotIn('jewel', text)

    ALL = (('take a crumb off the eye', 'cover (a call)'), ('zymurgy of the quux', 'Nothing here fits'), ('delete the shots', 'Read guards before'),
           ('what is the weather for the weekend', 'Nothing here fits'), ('zymurgy', 'Nothing here fits'))

    def written(self, words):
        """(the answer, every file that was written and every folder that was made for it, anywhere on this PC)."""
        before, WATCHED['files'], WATCHED['on'] = self.files(), set(), True
        try:
            out, err = self.search(words)
        finally:
            WATCHED['on'] = False
        self.assertEqual(err, '')
        new = {os.path.realpath(self.t / f) for f in self.files() if f not in before}
        return ' '.join(out.split()), sorted(new | WATCHED['files'])

    def nothing(self, why):
        """Each kind of question is answered, no file is written for it, and one that would have been written down says why it was not."""
        for asked, answer in self.ALL:
            with self.subTest(asked):
                out, files = self.written(asked)
                self.assertIn(answer, out)
                self.assertEqual(files, [])
                self.assertNotIn('It is written down in', out)
                if answer.startswith('Nothing'):
                    self.assertRegex(out, f'It is not written down, for .*{why}')

    def test_every_file_that_a_question_writes_is_one_of_two(self):
        two = [os.path.realpath(self.store / f) for f in (G.FILE, 'help-found-nothing.txt')]
        for asked, answer in self.ALL:
            with self.subTest(asked):
                out, files = self.written(asked)
                self.assertIn(answer, out)
                self.assertEqual(files, [f for f in two if f.endswith(G.FILE) and ' ' in asked or not f.endswith(G.FILE) and 'Nothing' in answer])
        self.assertIn(f'It is written down in {self.store / "help-found-nothing.txt"}', self.search('zymurgy')[0].replace('\n', ' '))
        self.assertEqual(set(self.files()), {os.path.join('store', G.FILE), os.path.join('store', 'help-found-nothing.txt')})

    def test_it_can_be_switched_off(self):
        for off in ('off', ' OFF '):
            with mock.patch.dict(os.environ, BENCH_ASKED_LOG=off):
                self.nothing('BENCH_ASKED_LOG is off')

    def test_without_a_store_nothing_is_written_and_nothing_is_said(self):
        os.environ.pop('BENCH_STORE')
        with mock.patch.dict(os.environ, TEMP=str(self.t), TMP=str(self.t)), mock.patch.object(tempfile, 'tempdir', str(self.t)):
            self.nothing('BENCH_STORE names no folder')
        os.environ['BENCH_STORE'] = str(self.t / 'no-such-folder')
        self.nothing('is no folder')

    def test_a_store_in_a_capture_folder_gets_nothing(self):
        shot = self.t / 'made0001.ARW'
        for at in (self.t, self.store):                         # beside the store, and in it
            shot = at / 'made0001.ARW'
            shot.write_bytes(b'')
            self.assertIsNone(G.home())
            self.nothing('Captures are only read')
            shot.unlink()

    def test_a_store_in_a_repository_or_in_a_closed_folder_gets_nothing(self):
        for repo in (self.t, self.store):
            (repo / '.git').mkdir()
            self.nothing('lies in a repository')
            (repo / '.git').rmdir()
        self.assertIsNotNone(G.home())
        for closed_ in ('strehl', 'StrehlCaptures'):            # the desktop's own, and the receiver's
            inside = self.t / closed_ / 'x'
            inside.mkdir(parents=True)
            with mock.patch.dict(os.environ, BENCH_STORE=str(inside), LOCALAPPDATA=str(self.t)):
                self.nothing('is closed' if closed_ == 'strehl' else 'captures of the rig')
        for inside in (ROOT / 'scripts', pathlib.Path(os.environ.get('LOCALAPPDATA', self.t)) / 'strehl'):
            with mock.patch.dict(os.environ, BENCH_STORE=str(inside)):
                self.assertIsNone(G.home(), inside)

    def test_a_link_that_leads_elsewhere_gets_nothing(self):
        (self.t / 'other.txt').write_text('mine\n')
        try:
            (self.store / G.FILE).symlink_to(self.t / 'other.txt')
        except OSError:
            self.skipTest('this user may make no links')
        self.search('take a crumb off the eye')
        self.assertEqual((self.t / 'other.txt').read_text(), 'mine\n')

    def test_a_log_that_cannot_be_written_disturbs_no_answer(self):
        (self.store / G.FILE).mkdir()
        self.assertIn('cover (a call)', self.search('take a crumb off the eye')[0])
        (self.store / G.FILE).rmdir()
        (self.store / G.FILE).write_text('')
        with mock.patch.object(G, 'open', side_effect=PermissionError, create=True):
            self.assertIn('cover (a call)', self.search('take a crumb off the eye')[0])
            self.assertIn('It is not written down, for', ' '.join(self.search('zymurgy')[0].split()))

    def test_the_command_prints_each_question_once_and_writes_nothing(self):
        for how, names, times in (('sure', ['cover', 'retouch'], 2), ('nothing', [], 1)):
            for _ in range(times):
                G.note(f'a question that was {how}', how, names)
        before, text = {f: (self.t / f).read_bytes() for f in self.files()}, io.StringIO()
        kept = [(ROOT / f).read_bytes() for f in ('scripts/test-help.py', 'scripts/bench/asked.txt')]
        with contextlib.redirect_stdout(text), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(G.main([str(self.store), str(self.t / 'none')]), 0)
        self.assertEqual(text.getvalue().count('a question that was sure'), 1)
        self.assertIn('a question that was sure   (2 times)', text.getvalue())
        self.assertLess(text.getvalue().index('was nothing'), text.getvalue().index('was sure'))
        self.assertIn('no asked-questions.txt in', err.getvalue())
        self.assertEqual({f: (self.t / f).read_bytes() for f in self.files()}, before)
        self.assertEqual([(ROOT / f).read_bytes() for f in ('scripts/test-help.py', 'scripts/bench/asked.txt')], kept)

    def test_the_page_and_the_readme_say_that_a_plain_name_stays(self):
        self.assertEqual(G.clean('kestrel looks soft at the eye'), 'kestrel looks soft at the eye')
        page = ' '.join(self.search('gathered')[0].split())
        readme = ' '.join((ROOT / 'scripts/bench/README.md').read_text(encoding='utf-8').split())
        for text in (page, readme):
            self.assertIn('a plain word', text)
            self.assertIn('stays', text)
        self.assertNotIn('a name that the bench does not know', page)
        self.assertNotIn('without paths and names of folders', readme)

    def test_both_have_a_page_and_are_found(self):
        for name, asked in (('taken', 'which of my new lines steals from another call'), ('gathered', 'show me the questions that people asked')):
            self.assertIn(f'python scripts/asked.py {name}', ' '.join(self.search(name)[0].split()))
            self.assertIn(f'{name} (a page)', self.search(asked)[0])
            self.assertRegex(sys.modules['bench.help'].screen(), rf'\b{name}\b')


if __name__ == '__main__':
    unittest.main()
