"""A page pulled apart: is it the photograph when it is flat, does a step that is switched off give what a real undo gives, and does a
second program find the same layers in the file?

Run: python scripts/test-bench-apart.py. No capture, some 400 MB among the temporary files. The steps of a photograph need BENCH_PROGRAM and
BENCH_HISTORY, programs built from this source; without them those tests are skipped and say so. The lines that are held here, and
the piles and pages that they are held on, stand in experiments/agent-toolbox-build/apart/. APART_REFERENCES names a folder
that `pages.py` filled before, with main's bench for example; without it this test makes one, in a process of its own.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import warnings

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np                                                              # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
HOME = tempfile.TemporaryDirectory(prefix='bench-apart-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
os.environ['BENCH_STORE'] = HOME.name
os.environ['STREHL_EDIT_HISTORY'] = 'on'
os.environ.pop('BENCH_LOCKS', None)
import bench                                                                    # noqa: E402
from bench import apart, draw, history as h, steps                                     # noqa: E402
from bench import compose as compose_call                                       # noqa: E402

LAID = sys.modules['bench.laid']
RECORD = HERE.parent / 'experiments' / 'agent-toolbox-build' / 'apart'
_spec = importlib.util.spec_from_file_location('apart_pages', RECORD / 'pages.py')
pages = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pages)
PROGRAM = os.environ.get('BENCH_PROGRAM')
HISTORY = os.environ.get('BENCH_HISTORY') or str(Path(PROGRAM or 'none').with_name('strehl-history.exe'))
LIVE = bool(PROGRAM) and Path(HISTORY).is_file()


def quiet(f, *given, **named):
    with contextlib.redirect_stdout(io.StringIO()) as out, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        got = f(*given, **named)
    return got, out.getvalue()


_references = []


def references():
    """The folder with what the steps give when they are really done, made by a process of its own."""
    if not _references:
        named = os.environ.get('APART_REFERENCES')
        folder = Path(named) if named else Path(HOME.name) / 'references'
        if not named:
            subprocess.run([sys.executable, str(RECORD / 'pages.py'), str(folder)], check=True, stdout=subprocess.DEVNULL)
        # Nothing here writes into it: what a test makes goes into a copy.
        _references.append(folder)
    return _references[0]


def seen(folder):
    """All that lies in a folder and below it: every name, its length, its SHA-256 and the time of its last change."""
    return {str(p.relative_to(folder)): (p.stat().st_size, p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) if p.is_file() else 'a folder'
            for p in sorted(folder.rglob('*'))}


def differ(a, b):
    return (a != b).any(-1)


class Of(unittest.TestCase):
    """A photograph of a pile in a store of its own, and a page of it."""

    many = 0

    def setUp(self):
        if not LIVE:
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM and a built strehl-history in BENCH_HISTORY')

    def store(self):
        Of.many += 1
        return Path(HOME.name) / f'store-{Of.many}'

    @contextlib.contextmanager
    def photograph(self, pile, steps_=None, author=pages.AGENT):
        """(S, the folder that is the photograph's own)."""
        store = pages.copied(pages.done(pile, references(), steps_), self.store())
        with pages.at(store):
            yield quiet(pages.opened, author)[0], store / 'made-with-settings'

    def page(self, S, *given, name='how it was made', **named):
        c, _ = quiet(lambda: compose_call(S, name, S.steps(*given, **named)))
        return c

    def made(self, pile, do, name):
        """The export of a copy of a pile on which `do(S)` was really done."""
        store = Path(HOME.name) / f'done-{pile}-{name}'
        if not store.is_dir():
            pages.copied(pages.done(pile, references()), store)
            with pages.at(store):
                quiet(lambda: do(pages.opened()))
        return quiet(pages.export, store)[0]

    def panes(self, c):
        """Each pane of a page as it covers it: {name: (cover [y, x], codes [y, x, 3])}, of the size of the page."""
        k = c.dpi / 25.4
        drawing, _ = quiet(c._drawn, k)[0]
        out = {}
        for p in drawing.parts:
            x, y, a = draw.layer(p.marks, drawing.size, k)
            W, H = (round(v * k) for v in drawing.size)
            whole = np.zeros((H, W, 4), np.uint16)
            whole[y:y + a.shape[0], x:x + a.shape[1]] = a
            out[p.name] = whole[..., 3], whole[..., :3]
        return out

    def laid(self, panes, order):
        """Panes that cover whole or not at all, one over the other."""
        out = np.zeros((*next(iter(panes.values()))[0].shape, 3), np.uint16)
        for name in order:
            cover, codes = panes[name]
            out[cover > 0] = codes[cover > 0]
        return out

    def held(self, pile, panes, R):
        """Which panes are not what their own step did, by itself: line A."""
        wrong = []
        names = [n for n, *_ in pages.SHEETS[pile]]
        for name, a, b in zip(names, R[:-1], R[1:]):
            cover, codes = panes[name]
            there = differ(a, b)
            if not np.array_equal(cover, there * np.uint16(65535)) or not np.array_equal(codes[there], b[there]):
                wrong.append(name)
        return wrong

    def after(self, pile):
        """The pictures after each step that has a sheet, from copies that stopped there."""
        R, _ = quiet(pages.references, pile, references())
        return R if pile != 'four' else [R[0], R[1], quiet(pages.bare_contrast, references())[0]]


class Flat(Of):
    """Line A."""

    def test_flat_it_is_the_export_and_every_pane_by_itself_is_its_step(self):
        for pile in pages.PILES:
            with self.subTest(pile), self.photograph(pile) as (S, folder):
                export = quiet(pages.export, pages.done(pile, references()))[0]
                c = self.page(S)
                a, _ = quiet(c.picture)
                self.assertEqual((a.shape, a.dtype), (export.shape, np.uint16))
                self.assertEqual(int(differ(a, export).sum()), 0)
                sheets = S.steps().sheets
                self.assertEqual([(s.name, s.by, s.ns) for s in sheets[1:]], pages.SHEETS[pile])
                self.assertEqual(self.held(pile, self.panes(c), self.after(pile)), [])
                c.apart, c.turn, c.tilt = 1, 52, 8
                self.assertNotEqual(quiet(c.picture)[0].shape, a.shape)
                c.apart = c.turn = c.tilt = 0
                np.testing.assert_array_equal(quiet(c.picture)[0], export)

    def test_a_pane_left_out_by_hand_is_missed_exactly_where_it_was_the_last(self):
        R = self.after('one')
        top = np.zeros(R[0].shape[:2], int)
        for k in (1, 2, 3):
            top[differ(R[k], R[k - 1])] = k
        self.assertEqual([int((top == k).sum()) for k in (1, 2, 3)], pages.COUNTED['one']['the last to change'])
        with self.photograph('one') as (S, _):
            panes = self.panes(self.page(S))
            names = list(panes)
            np.testing.assert_array_equal(self.laid(panes, names), R[-1])
            for k in (1, 2, 3):
                without = self.laid(panes, [n for n in names if n != names[k]])
                np.testing.assert_array_equal(differ(without, R[-1]), top == k)
            self.assertTrue(differ(self.laid(panes, [names[0], names[2], names[1], names[3]]), R[-1]).any())

    def test_a_pile_of_whole_pictures_is_told_from_one_of_steps(self):
        real = LAID.Drawer.step
        with self.photograph('one') as (S, _):
            c = self.page(S)

            def whole(it, q, under, strength, show='after'):
                it.picture(q, [], strength)
            with mock.patch.object(LAID.Drawer, 'step', whole):
                np.testing.assert_array_equal(quiet(c.picture)[0], self.after('one')[-1])                # flat it looks right
                self.assertIn('deeper', self.held('one', self.panes(c), self.after('one')))
        with self.photograph('two') as (S, _):
            c = self.page(S)
            x, y, w, high = pages.BOX['over the edge']

            def cut(it, q, under, strength, show='after'):
                real(it, q, under, strength, show)
                if it.name == 'over the edge':
                    m = it.out[-1]
                    it.out[-1] = m._replace(cover=draw.Lazy(m.cover.shape, lambda a, b, c_, d: m.cover[a:b, c_:d] * np.float32(
                        [[y <= v < y + high and x <= u < x + w for u in range(c_, d)] for v in range(a, b)])))
            with mock.patch.object(LAID.Drawer, 'step', cut):
                self.assertTrue(differ(quiet(c.picture)[0], self.after('two')[-1]).any())
                self.assertEqual(self.held('two', self.panes(c), self.after('two')), ['over the edge'])
        self.assertGreater(pages.COUNTED['two']['outside the box of step 5'], 0)

    def test_the_steps_of_a_person_are_seen_and_not_made_up(self):
        R = self.after('three')
        with self.photograph('three') as (S, _):
            c = self.page(S)
            panes = self.panes(c)
            self.assertEqual(self.held('three', panes, R), [])
            names = [n for n, *_ in pages.SHEETS['three']]
            self.assertTrue(differ(self.laid(panes, [n for n in panes if n != 'step 2']), R[-1]).any())                # the contrast left out
            false = panes | {'step 2': (panes['step 2'][0], panes['calm skin'][1])}                                    # and made up
            self.assertEqual(self.held('three', false, R), ['step 2'])
            both = [self.page(S)]
            real = steps._readable
            with mock.patch.object(steps, '_readable', lambda S_, upto: upto != 2 and real(S_, upto)):
                got = [(s.name, s.by, s.ns) for s in S.steps().sheets[1:]]
            self.assertNotEqual(got, pages.SHEETS['three'])                         # "it cannot be had", said of the contrast
            said = repr(both[0])
            self.assertIn('set anew by step 4, of the person', said)
            self.assertNotIn('did nothing', said)
            self.assertEqual(said.count('No agent switches it off'), 2)
            self.assertEqual(len(names), 5)

    def test_the_page_signs_as_nobody(self):
        """No road leads from the page's code to a person's name, and every question that it asks is an agent's."""
        asked, real = [], subprocess.run

        def run(args, *a, **k):
            if k.get('input'):
                asked.append((list(map(str, args)), json.loads(k['input'])))
            return real(args, *a, **k)
        with self.photograph('three') as (S, _), mock.patch.object(h.subprocess, 'run', run):
            c = self.page(S)
            quiet(c.pane, 'calm skin', None)
            quiet(c.picture)
        self.assertGreater(len(asked), 5)
        self.assertTrue(all('--person' not in args and ask['by']['kind'] == 'agent' for args, ask in asked))
        self.assertLessEqual({ask['call'] for _, ask in asked}, {'report', 'settings', 'undo', 'begin'})
        for file in ('steps', 'compose', 'apart', 'panes', 'psd', 'laid'):
            self.assertEqual(signs(Path(bench.__file__).with_name(f'{file}.py').read_text('utf-8')), [], file)
        self.assertEqual(signs("run([program, '--person'])"), ["'--person'"])
        self.assertEqual(signs("_ask(S, 'undo', by={'kind': 'person'})"), ["'kind': 'person'"])

    def test_the_steps_without_a_page(self):
        with self.photograph('one') as (S, _):
            mine, theirs = S.steps(), h.Kept.steps(S)
            each = lambda rows: [(r.n, r.name, r.by, r.says, r.why) for r in rows]
            self.assertEqual(each(mine), each(theirs))
            R = self.after('one')
            for k, s in enumerate(mine):
                np.testing.assert_array_equal(quiet(lambda: s.before)[0], R[k])
                np.testing.assert_array_equal(quiet(lambda: s.after)[0], R[k + 1])
                np.testing.assert_array_equal(quiet(lambda: s.mask)[0], differ(R[k], R[k + 1]))
            self.assertRegex(repr(mine), r'night agent +"deeper": exposure -0\.3')
            self.assertEqual(repr(mine).count('\n'), 2)

    def test_what_did_nothing_says_so_and_a_flat_page_says_what_show_is(self):
        with self.photograph('one') as (S, _):
            quiet(h.record, S, {'glints': S.settings.get('glints')} if S.settings.get('glints') else {'saturation': 1e-7}, name='nothing')
            c = self.page(S)
            np.testing.assert_array_equal(quiet(c.picture)[0], self.after('one')[-1])
            said = repr(c)
            self.assertRegex(said, "'nothing' is step 4.*It did nothing")
            self.assertIn('the page is flat, so its steps are pictures', said)
            self.assertNotIn('the page is flat', repr(self.page(S, show='after', name='after')))

    def test_under_a_frame(self):
        with self.photograph('one') as (S, _):
            S.frame = {'crop': (40, 60, 500, 700), 'turn': 90}
            file = Path(HOME.name) / 'framed.tiff'
            quiet(lambda: bench.develop(S, pages.answer(S), out=file))
            import tifffile
            c = self.page(S)
            np.testing.assert_array_equal(quiet(c.picture)[0], tifffile.imread(file))
            self.assertIn('S.frame', repr(c))


def signs(text):
    """Where a text signs for a person."""
    import re
    return re.findall(r"""['"]--person['"]|['"]kind['"]: ['"]person['"]""", text)


class Off(Of):
    """Line B."""

    def test_a_step_switched_off_is_a_real_undo(self):
        for pile in pages.PILES:
            mine = [(name, ns) for name, by, ns in pages.SHEETS[pile] if by != 'the person']
            some = [[one] for one in mine] + ([mine[:2], [mine[0], mine[-1]]] if pile in ('one', 'two') else [])
            with self.photograph(pile) as (S, folder):
                c = self.page(S)
                flat, _ = quiet(c.picture)
                before, kept = seen(folder), self.panes(c)
                changed = 0
                for off in some:
                    with self.subTest(pile, off=[n for n, _ in off]):
                        for name, _ in off:
                            c.pane(name, None)
                        got, _ = quiet(c.picture)
                        want = self.made(pile, lambda T: [h.undo(T, step=n) for _, ns in reversed(off) for n in ns], '-'.join(str(ns[0]) for _, ns in off))
                        self.assertEqual(int(differ(got, want).sum()), 0)
                        changed += differ(self.laid(kept, [n for n in kept if n not in [m for m, _ in off]]), want).any()
                        c = self.page(S)
                        np.testing.assert_array_equal(quiet(c.picture)[0], flat)                            # on again
                self.assertGreater(changed, 0)          # the saved panes without that one are not it: the steps above are run again
                self.assertEqual(seen(folder), before)

    def test_what_would_be_seen_if_the_photograph_had_changed(self):
        with self.photograph('one') as (S, folder):
            before = seen(folder)
            layer = next(p for p in (folder / 'master.strehl-history').iterdir())
            files = [layer, folder / 'master.strehl-history.jsonl', folder / 'master.strehl-history.spare.jsonl', folder / 'master.strehl-edits.json']

            def one_byte():
                a = bytearray(layer.read_bytes())
                a[len(a) // 2] ^= 1
                layer.write_bytes(a)
            plants = [one_byte, lambda: files[1].write_bytes(files[1].read_bytes() + b'\n'), lambda: files[2].write_bytes(files[2].read_bytes() + b'\n'),
                      lambda: (folder / 'one-more').write_bytes(b''), lambda: files[3].write_bytes(files[3].read_bytes())]
            for plant in plants:
                saved = folder.with_name('saved')
                shutil.copytree(folder, saved)
                plant()
                self.assertNotEqual(seen(folder), before)
                shutil.rmtree(folder)
                saved.rename(folder)
                self.assertEqual(seen(folder), before)

    def test_what_another_program_changed_is_a_line_and_a_sheet(self):
        with self.photograph('one') as (S, folder):
            file = folder / 'master.strehl-edits.json'
            d = json.loads(file.read_text('utf-8'))
            d['global']['contrast'] = 25.0
            file.write_text(json.dumps(d), 'utf-8')
            lines = lambda: len((folder / 'master.strehl-history.jsonl').read_bytes().splitlines())
            was = lines()
            first = S.steps()
            once = lines()
            self.assertGreater(once, was)
            S.steps()
            self.assertEqual(lines(), once)
            self.assertTrue(any(s.person and 'contrast' in ' '.join(r.says for r in first if r.n in s.ns) for s in first.sheets), repr(first))
            c = self.page(S)
            import tifffile
            out = Path(HOME.name) / 'found.tiff'
            quiet(lambda: bench.develop(S, pages.answer(S), out=out))
            np.testing.assert_array_equal(quiet(c.picture)[0], tifffile.imread(out))

    def test_five_lines_in_one_step(self):
        def legs(S):
            with h.step('legs', 'all of them'):
                for k, v in (('exposure', -.2), ('contrast', 8), ('vibrance', 20), ('saturation', 10), ('shadows', 15)):
                    h.record(S, {k: v}, name='legs')
        with self.photograph('one', 0) as (S, folder):
            quiet(legs, S)
            c = self.page(S)
            self.assertEqual([s.name for s in S.steps().sheets], [steps.FIRST, 'legs'])
            flat, _ = quiet(c.picture)
            quiet(c.pane, 'legs', None)
            other = pages.copied(folder.parent, self.store())
            with pages.at(other):
                T = quiet(pages.opened)[0]
                quiet(h.undo, T, step='legs')
            np.testing.assert_array_equal(quiet(c.picture)[0], quiet(pages.export, other)[0])
            quiet(h.undo, S, step=S.steps()[2].n)           # one of the five taken back by its number: the sheet holds the other four
            c = self.page(S)
            self.assertEqual(len(S.steps().sheets[1].ns), 4)
            self.assertTrue(differ(quiet(c.picture)[0], flat).any())


class Unhealthy(Of):
    """Line L: the pile is the export, or there is no pile and words say why."""

    def equal(self, S, folder, name='p'):
        """The page of S against the export of a copy of its folder."""
        other = pages.copied(folder.parent, self.store())
        c = self.page(S, name=name)
        np.testing.assert_array_equal(quiet(c.picture)[0], quiet(pages.export, other)[0])
        return c

    def test_no_history(self):
        with pages.at(self.store()), mock.patch.dict(os.environ):
            os.environ.pop('STREHL_EDIT_HISTORY')
            S = quiet(pages.opened)[0]
            c = self.page(S)
            self.assertEqual(len(c._read()['panes']), 1)
            out = Path(HOME.name) / 'none.tiff'
            quiet(lambda: bench.develop(S, out=out))
            import tifffile
            np.testing.assert_array_equal(quiet(c.picture)[0], tifffile.imread(out))
            self.assertIn('STREHL_EDIT_HISTORY=on', repr(S.steps()))
            self.assertIn('STREHL_EDIT_HISTORY=on', repr(c))

    def test_the_switch_is_off_and_a_history_is_there(self):
        for pile, k in (('three', 2), ('one', 3)):
            with self.subTest(pile), self.photograph(pile, k) as (S, folder):
                want = quiet(self.page(S).picture)[0]
                before = seen(folder)
                with mock.patch.dict(os.environ):
                    os.environ.pop('STREHL_EDIT_HISTORY')
                    T = quiet(pages.opened)[0]
                    try:
                        got = quiet(self.page(T, name='off').picture)[0]
                    except (ValueError, RuntimeError) as why:
                        self.assertRegex(str(why), 'STREHL_EDIT_HISTORY')
                    else:
                        np.testing.assert_array_equal(got, want)
                self.assertEqual(seen(folder), before)

    def damaged(self, folder, both=True):
        for name in ('master.strehl-history.jsonl', 'master.strehl-history.spare.jsonl')[:2 if both else 1]:
            lines = (folder / name).read_bytes().splitlines(keepends=True)
            lines[2] = lines[2][:50] + b'\n'
            (folder / name).write_bytes(b''.join(lines))

    def test_a_line_is_damaged_and_then_shut_out(self):
        with self.photograph('one') as (S, folder):
            self.damaged(folder)
            S = quiet(pages.opened)[0]
            why = h.Kept.history(S).read_only
            with self.assertRaises(ValueError) as told:
                S.steps()
            self.assertIn(why.split('.')[0][:60], str(told.exception))
            self.assertFalse((S.folder / 'pages').exists())
            quiet(pages.person, S, 'shut out')
            S = quiet(pages.opened)[0]
            c = self.equal(S, folder)
            self.assertRegex(repr(S.steps()), 'no step tells what it held')
            self.assertRegex(repr(c), 'no step tells what it held')

    def test_a_file_of_the_history_is_gone(self):
        with self.photograph('one') as (S, folder):
            (folder / 'master.strehl-history.jsonl').unlink()
            self.equal(quiet(pages.opened)[0], folder)
            self.assertEqual([s.name for s in quiet(S.steps)[0].sheets[1:]], ['deeper', 'calm skin', 'dim spot'])
        with self.photograph('one') as (S, folder):
            for name in ('master.strehl-history.jsonl', 'master.strehl-history.spare.jsonl'):
                (folder / name).unlink()
            S = quiet(pages.opened)[0]
            other = pages.copied(folder.parent, self.store())
            c = self.page(S)
            self.assertEqual(len(c._read()['panes']), 1)
            out = Path(HOME.name) / 'gone.tiff'
            with pages.at(other):
                quiet(lambda: bench.develop(pages.opened(), out=out))
            import tifffile
            np.testing.assert_array_equal(quiet(c.picture)[0], tifffile.imread(out))
            notice = h.Kept.history(S).noticed
            self.assertTrue(notice)
            self.assertIn(notice[0], repr(c))

    def test_the_pixels_of_a_layer_are_gone(self):
        with self.photograph('one') as (S, folder):
            sha = S.steps()[1].row.all['files'][0]['sha256']
            (folder / 'master.strehl-history' / sha).unlink()
            with self.assertRaisesRegex(ValueError, 'step 2, calm skin'):
                S.steps()

    def refused(self, S, folder, name, n):
        c = self.page(S)
        page, before = c.file.read_bytes(), seen(folder)
        with self.assertRaises(h.Refused) as told:
            c.pane(name, None)
        self.assertEqual((c.file.read_bytes(), seen(folder)), (page, before))
        with pages.at(pages.copied(folder.parent, self.store())):
            with self.assertRaises(h.Refused) as real:
                quiet(lambda: h.undo(pages.opened(), step=n))
        self.assertTrue(str(told.exception).startswith(str(real.exception).rstrip('.')), (str(told.exception), str(real.exception)))
        return str(real.exception)

    def test_what_undo_refuses_the_page_refuses_in_its_words(self):
        with self.photograph('one') as (S, folder):
            quiet(pages.person, S, 'hold', place=h._place(S, (300, 620, 20, 20)), name='the skin')
            self.assertIn('holds', self.refused(quiet(pages.opened)[0], folder, 'calm skin', 2))
            self.refused(quiet(pages.opened)[0], folder, 'deeper', 1)
        with self.photograph('three') as (S, folder):
            self.assertIn("person's", self.refused(S, folder, 'step 2', 2))
        with self.photograph('one', 0) as (S, folder):                      # a person's change of what an agent brought
            quiet(h.record, S, {'regions': [REGION]}, name='a region')
            now = pages.person(S, 'begin')['settings']
            now['regions'][0]['adjustments']['exposure'] = .4
            pages.person(S, 'step', settings=now)
            self.assertIn('rests on', self.refused(quiet(pages.opened)[0], folder, 'a region', 1))

    def test_a_layer_that_was_made_of_the_picture_beneath(self):
        with self.photograph('two') as (S, folder):
            c = self.page(S)
            quiet(c.pane, 'first shade', None)
            other = pages.copied(folder.parent, self.store())
            with pages.at(other):
                T = quiet(pages.opened)[0]
                _, words = quiet(h.undo, T, step=2)
            np.testing.assert_array_equal(quiet(c.picture)[0], quiet(pages.export, other)[0])
            late = [line.strip() for line in words.splitlines() if 'still shows' in line]
            self.assertTrue(late, words)
            for line in late:
                self.assertIn(line, repr(c))

    def test_a_layer_beyond_a_limit(self):
        with self.photograph('one') as (S, folder):
            pages.person(S, 'limit', only='toned')
            T = quiet(pages.opened)[0]
            quiet(h.layer, T, T.light[200:240, 200:240] * .5, at=(200, 200), marks=['drawn'], name='too far')
            n = h.Kept.steps(T)[-1].n
            line = next(r.n for r in h.Kept.history(T) if r.act == 'limit')
            self.assertIn('too far', [q['name'] for q in json.loads((folder / 'master.strehl-edits.json').read_text('utf-8'))['layers']])
            c = self.equal(T, folder)
            self.assertNotIn('too far', c._read()['panes'])
            self.assertRegex(repr(c), rf'step {n}, too far, .*beyond the limit of line {line}')

    def test_a_step_without_pixels_is_named_as_what_it_is(self):
        with self.photograph('one') as (S, folder):
            quiet(h.record, S, None, kind='rule', what={'rule': 'no plane under 12'}, marks=['chosen'], name='a rule')
            c = self.equal(quiet(pages.opened)[0], folder)
            self.assertRegex(repr(c), "a rule, by night agent, is of the kind 'rule'")
            self.assertNotIn('did nothing', repr(c))
        with self.photograph('one', 0) as (S, folder):
            quiet(h.record, S, {'regions': [REGION]}, name='a region')
            T = quiet(pages.opened, pages.OTHER)[0]
            more = json.loads(json.dumps(h._stands(T)['regions']))
            more[0]['adjustments']['exposure'] = .4
            quiet(h.record, T, {'regions': more}, name='brighter there')
            quiet(h.undo, T, step=1)
            T = quiet(pages.opened)[0]
            c = self.equal(T, folder)
            self.assertRegex(repr(c), 'step 2, brighter there, by second agent, waits: ')
            self.assertNotIn('did nothing', repr(c))

    def test_merged_again(self):
        from bench import small
        with self.photograph('one') as (S, folder):
            old = folder / 'master.tiff'
            shutil.copyfile(old, folder / 'the-first.tiff')
            small.write(old, small.light(soft=True))
            quiet(pages.person, S, 'merged again')
            S = quiet(pages.opened)[0]
            S.master = str(old)
            c = self.equal(S, folder)
            self.assertRegex(repr(c), 'merged again there, and every sheet shows the new merge')

    def test_names(self):
        with self.photograph('one', 0) as (S, folder):
            for v in (-.1, -.2):
                quiet(h.record, S, {'exposure': v}, name='deeper')
            for v in (5, 9):
                quiet(h.record, S, {'contrast': v})
            c = self.equal(S, folder)
            names = [s.name for s in S.steps().sheets]
            self.assertEqual((len(names), len(set(names)), len(c._read()['panes'])), (5, 5, 5))

    def test_a_persons_step_between_two_lines_of_one(self):
        with self.photograph('one', 0) as (S, folder):
            with h.step('legs'):
                quiet(h.record, S, {'exposure': -.2}, name='legs')
                pages.slide(S, contrast=15.0)
                quiet(h.begin_again if hasattr(h, 'begin_again') else (lambda T: h._ask(T, 'begin')), S)
                quiet(h.record, S, {'vibrance': 20}, name='legs')
            S = quiet(pages.opened)[0]
            try:
                c = self.equal(S, folder)
            except ValueError as why:
                self.assertIn('legs', str(why))
            else:
                self.assertEqual({n for s in S.steps().sheets for n in s.ns}, {r.n for r in S.steps()})
                self.assertTrue(repr(c))

    def test_a_persons_undo_of_their_own(self):
        """The one named case: those between lie together in the next sheet that can be read."""
        with self.photograph('one', 0) as (S, folder):
            pages.slide(S, contrast=15.0)
            S = quiet(pages.opened)[0]
            quiet(h.record, S, {'exposure': -.2}, name='deeper')
            quiet(h.record, S, {'vibrance': 20}, name='more colour')
            pages.person(S, 'undo', number=1)
            S = quiet(pages.opened)[0]
            quiet(h.record, S, {'shadows': 10}, name='open')
            c = self.equal(S, folder)
            self.assertEqual([s.name for s in S.steps().sheets[1:]], ['deeper', 'more colour', 'open'] if len(S.steps().sheets) == 4 else
                             ['deeper and more colour and open'])
            self.assertTrue(repr(c))

    def test_a_pile_that_hides_what_it_is_fails(self):
        """The plant: the lowest sheet is simply the export, and nothing above it is said."""
        with self.photograph('one') as (S, folder):
            quiet(h.record, S, None, kind='rule', what={'rule': 'x'}, name='a rule')
            S = quiet(pages.opened)[0]
            lazy = steps.Steps([], [steps.Leaf(S, steps.FIRST, upto=99, show='after')])
            with mock.patch.object(steps, 'of', lambda *a, **k: lazy):
                c, _ = quiet(lambda: compose_call(S, 'lazy', lazy))
                said = repr(c)
                np.testing.assert_array_equal(quiet(c.picture)[0], self.after('one')[-1])
            self.assertNotIn('a rule', said)
            self.assertNotIn('deeper', said)


REGION = {'id': 'there', 'name': 'there', 'note': '', 'feather': .2, 'enabled': True, 'adjustments': {'exposure': .8},
          'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}}


if __name__ == '__main__':
    unittest.main()
