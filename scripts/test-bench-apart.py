"""A page pulled apart: is it the photograph when it is flat, does a step that is switched off give what a real undo gives, and does a
second program find the same layers in the file?

Run: python scripts/test-bench-apart.py. No capture, some 400 MB among the temporary files. The steps of a photograph need BENCH_PROGRAM and
BENCH_HISTORY, programs built from this source; without them those tests are skipped and say so. The lines that are held here, and
the piles and pages that they are held on, stand in experiments/agent-toolbox-build/apart/. Every export that a page is held against is
made there by a process of its own. APART_MAIN names the folder scripts/ of another tree that shall make them, main's for example;
without it this tree does. APART_REFERENCES names a folder that `pages.py` filled before.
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

LAID, MARKS = sys.modules['bench.laid'], sys.modules['bench.marks']
RECORD = HERE.parent / 'experiments' / 'agent-toolbox-build' / 'apart'
_spec = importlib.util.spec_from_file_location('apart_pages', RECORD / 'pages.py')
pages = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pages)
pages.without_an_engine()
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


def exported(store, how='the history', frame=None, name='made with settings', master=None):
    """The export of the photograph of a store as it stands now, made by a process of its own. The store is one that no page sees."""
    import tifffile
    exported.many = getattr(exported, 'many', 0) + 1
    out = Path(HOME.name) / f'export-{exported.many}.tiff'
    run = subprocess.run([sys.executable, str(RECORD / 'pages.py'), '--export', str(store), str(out), how, json.dumps(frame), name, json.dumps(master)],
                         capture_output=True, text=True, encoding='utf-8')
    if run.returncode:
        raise AssertionError(run.stderr[-800:])
    return tifffile.imread(out)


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
        pages.copied(pages.done(pile, references()), store)
        with pages.at(store):
            quiet(lambda: do(pages.opened()))
        return exported(store)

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
            quiet(h.record, S, {'saturation': 1e-7}, name='nothing')
            c = self.page(S)
            np.testing.assert_array_equal(quiet(c.picture)[0], self.after('one')[-1])
            said = repr(c)
            self.assertRegex(said, "'nothing' is step 4.*It did nothing")
            self.assertIn('the page is flat, so its steps are pictures', said)
            self.assertNotIn('the page is flat', repr(self.page(S, show='after', name='after')))

    def test_the_export_is_the_right_one(self):
        """The three planted faults of the reference itself."""
        right = quiet(pages.export, pages.done('one', references()))[0]
        store = pages.copied(pages.done('one', references()), self.store())
        np.testing.assert_array_equal(exported(store), right)
        self.assertGreater(int(differ(exported(store, 'the settings file'), right).sum()), pages.COUNTED['one']['the last to change'][0] // 2)
        store = pages.copied(pages.done('one', references(), 0), self.store())
        file, heals = store / 'made-with-settings' / 'master.strehl-edits.json', lambda d: len(d.get('heals') or [])
        with pages.at(store):                       # a heal that another program wrote into the settings, and that its person took back
            S = quiet(pages.opened)[0]
            d, (W, H) = json.loads(file.read_text('utf-8')), S.lying
            x, y, _, _ = S.lies((180, 430, 1, 1))
            d['heals'] = [{'center': [(x + .5) / W, (y + .5) / H], 'radius': [20 / W, 20 / H], 'source_offset': [60 / W, 0.0]}]
            file.write_text(json.dumps(d), 'utf-8')
            S = quiet(pages.opened)[0]
            left_on = exported(pages.copied(store, self.store()))
            pages.person(S, 'undo', number=S.steps()[-1].n)
            self.assertEqual((heals(json.loads(file.read_text('utf-8'))), heals(h.offered(quiet(pages.opened)[0])[0])), (1, 0))
        right = exported(store)
        np.testing.assert_array_equal(right, quiet(pages.export, pages.done('one', references(), 0))[0])
        self.assertTrue(differ(exported(store, 'a dict'), right).any())
        self.assertTrue(differ(left_on, right).any())                                                          # the step left on

    def test_a_layered_file_of_the_flat_page_holds_the_pictures(self):
        R = self.after('one')
        with self.photograph('one') as (S, _):
            c = self.page(S, show='mask')
            self.assertIn('the page is flat, so its steps are pictures', repr(c))
            file = Path(HOME.name) / 'flat.psd'
            quiet(c.write, file)
            layers, _ = quiet(bench.panes, file)
            np.testing.assert_array_equal(layers.flat(), R[-1])
            deeper = layers['deeper']
            x, y, w, high = deeper.place
            cut, there = np.s_[y:y + high, x:x + w], differ(R[1], R[0])
            self.assertEqual(int(there.sum()), int(there[cut].sum()))
            np.testing.assert_array_equal(deeper.dots[..., 3] > 0, there[cut])
            np.testing.assert_array_equal(deeper.dots[..., :3][there[cut]], R[1][cut][there[cut]])

    def test_the_first_page_is_cut_as_its_person_cut_the_photograph(self):
        with self.photograph('one', 0) as (S, folder):
            file = folder / 'master.strehl-edits.json'
            now = json.loads(file.read_text('utf-8'))
            # The upright 600 x 900 lies as 900 x 600: this is x 120 to 480 and y 90 to 720 of the upright one.
            now['crop'] = {'min': [.2, .2], 'max': [.9, .8], 'angle_deg': 0.0}
            file.write_text(json.dumps(now), 'utf-8')
            S = quiet(pages.opened)[0]
            self.assertNotIn('frame', S.state)
            c, said = quiet(lambda: compose_call(S, 'the first', page=(100, 175)))
            self.assertIn("taken from its person's settings", said)
            self.assertEqual(tuple(S.frame.crop), (120, 90, 360, 630))
            quiet(h.record, S, {'exposure': -.3}, name='deeper')
        other = pages.copied(folder.parent, self.store())
        with pages.at(other):
            S = quiet(pages.opened)[0]
            c = self.page(S)
            a = quiet(c.picture)[0]
            self.assertEqual(a.shape, (360, 630, 3))                        # as the desktop has it: such a crop lies as the file does
            np.testing.assert_array_equal(a, exported(pages.copied(folder.parent, self.store()), frame={'crop': [120, 90, 360, 630], 'turn': 90}))

    def test_under_a_frame(self):
        with self.photograph('one') as (S, folder):
            frame = {'crop': (40, 60, 500, 700), 'turn': 90}
            S.frame = frame
            c = self.page(S)
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(pages.copied(folder.parent, self.store()), frame=frame))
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
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(pages.copied(folder.parent, self.store())))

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
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(other))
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
        np.testing.assert_array_equal(quiet(c.picture)[0], exported(other))
        return c

    def test_no_history(self):
        store = self.store()
        with pages.at(store), mock.patch.dict(os.environ):
            os.environ.pop('STREHL_EDIT_HISTORY')
            S = quiet(pages.opened)[0]
            c = self.page(S)
            self.assertEqual(len(c._read()['panes']), 1)
            other = pages.copied(store, self.store())
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(other, 'the settings file'))
            self.assertIn('STREHL_EDIT_HISTORY=on', repr(S.steps()))
            self.assertIn('STREHL_EDIT_HISTORY=on', repr(c))

    def test_a_history_is_there_and_its_program_is_not(self):
        """The settings file alone would be shown as if nobody had done anything: it is refused."""
        from bench import steps as its
        with self.photograph('one') as (S, folder), mock.patch.object(h, '_program', side_effect=FileNotFoundError('no strehl-history')):
            S = quiet(pages.opened)[0]
            with self.assertRaisesRegex(FileNotFoundError, 'no strehl-history'):
                its.of(S)
        with pages.at(self.store()), mock.patch.object(h, '_program', side_effect=FileNotFoundError('no strehl-history')):
            self.assertEqual(len(its.of(quiet(pages.opened)[0]).sheets), 1)         # without a history there is nothing to ask

    def test_a_step_of_another_photograph(self):
        """Refused, also where this photograph has a step of the same number: that one was laid instead."""
        with self.photograph('one') as (S, folder):
            c = self.page(S)
            other = quiet(bench.stack, 'made')[0]
            quiet(h.record, other, {'exposure': -.2}, name='elsewhere')
            before = c.file.read_bytes()
            for its in (other.steps()[0], other.steps().sheets[1]):
                with self.assertRaisesRegex(ValueError, "belongs to made with settings, and that step to made"):
                    c.pane('elsewhere', its)
            self.assertEqual(c.file.read_bytes(), before)

    def told(self, S):
        """What S.steps() or the page says that it cannot show them."""
        try:
            quiet(self.page(S, name='told').picture)
        except (ValueError, LookupError) as why:
            return str(why)

    def test_a_history_that_gives_no_page_says_what_is_in_the_way(self):
        """Healthy, and a hold keeps the steps from being taken back on a copy: the words name the step and the hold."""
        place = lambda S: h._place(S, (100, 100, 60, 60))
        with self.subTest('a step beyond a limit, and a hold'), self.photograph('one', 0) as (S, folder):
            quiet(h.record, S, {'exposure': -.3}, name='deeper')
            quiet(pages.person, S, 'hold', place=place(S), name='the shoulder')
            quiet(pages.person, S, 'limit', only='chosen')
            S = quiet(pages.opened)[0]
            before = seen(folder)
            self.assertRegex(self.told(S) or '', r"step 1, deeper, is taken back on a copy.*holds.*the shoulder.*nothing was changed")
            self.assertEqual(seen(folder), before)
        with self.subTest("the same under a step of the person's own: S.steps() answers, and the page does not"), self.photograph('one', 0) as (S, folder):
            quiet(h.record, S, {'exposure': -.3}, name='deeper')
            pages.slide(S, whites=4.0)
            quiet(pages.person, S, 'hold', place=place(S), name='the shoulder')
            quiet(pages.person, S, 'limit', only='chosen')
            self.assertRegex(self.told(quiet(pages.opened)[0]) or '', r"step 1, deeper, is taken back on a copy.*holds.*the shoulder.*nothing was changed")

    def test_the_switch_is_off_and_a_history_is_there(self):
        for pile, k in (('three', 2), ('one', 3)):
            with self.subTest(pile), self.photograph(pile, k) as (S, folder):
                want = quiet(self.page(S).picture)[0]
                before = seen(folder)
                with mock.patch.dict(os.environ):
                    os.environ.pop('STREHL_EDIT_HISTORY')
                    T = quiet(pages.opened)[0]
                    c = self.page(T, name='off')
                    self.assertEqual([(s.name, s.by, s.ns) for s in T.steps().sheets[1:]], pages.SHEETS[pile][:k])
                    np.testing.assert_array_equal(quiet(c.picture)[0], want)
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
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(other, 'the settings file'))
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

    def test_a_hold_that_came_after_a_step_was_switched_off(self):
        """The page opens all the same, and can be put right step by step; another step still asks the photograph."""
        with self.photograph('one') as (S, folder):
            c = self.page(S)
            for n in ('calm skin', 'dim spot'):
                quiet(c.pane, n, None)
            quiet(pages.person, S, 'hold', place=h._place(S, (300, 620, 20, 20)), name='the skin')
            quiet(pages.person, S, 'hold', place=h._place(S, (440, 320, 10, 10)), name='the spot')
            S = quiet(pages.opened)[0]
            c = quiet(lambda: compose_call(S, 'how it was made'))[0]
            quiet(c.pane, 'word', 'a word', box=(1, 1))
            quiet(c.pane, 'word', None)
            with self.assertRaisesRegex(h.Refused, "holds.*'deeper' was not switched off"):
                c.pane('deeper', None)
            self.assertRegex(repr(c), r'holds.*S\.steps\(\)')
            with self.assertRaisesRegex(h.Refused, 'holds.*S.steps'):              # it cannot be drawn so, and says how it is put right
                quiet(c.picture)
            c = self.page(S)
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(pages.copied(folder.parent, self.store())))

    def test_an_old_refusal_does_not_stand_in_the_way_of_another_step(self):
        with self.photograph('two') as (S, folder):
            c = self.page(S)
            quiet(c.pane, 'over the edge', None)
            x, y, w, high = pages.BOX['over the edge']
            quiet(pages.person, S, 'hold', place=h._place(S, (x + 90, y + 60, 10, 10)), name='the edge')
            S = quiet(pages.opened)[0]
            c = quiet(lambda: compose_call(S, 'how it was made'))[0]
            quiet(c.pane, 'a pit', None)                                            # far from what is held
            with self.assertRaisesRegex(h.Refused, "'deeper' was not switched off"):
                c.pane('deeper', None)

    def test_what_would_not_fit_without_a_step(self):
        some = lambda a: [REGION | {'id': f'{a}{i}', 'name': f'{a}{i}'} for i in range(70)]             # Strehl takes 128 at most
        with self.photograph('one', 0) as (S, folder):
            for regions, name in ((some('a'), 'seventy'), ([], 'none'), (some('b'), 'seventy others')):
                quiet(h.record, S, {'regions': regions}, name=name)
            self.assertIn('do not fit each other', self.refused(quiet(pages.opened)[0], folder, 'none', 2))

    def test_a_layer_that_was_made_of_the_picture_beneath(self):
        with self.photograph('two') as (S, folder):
            c = self.page(S)
            quiet(c.pane, 'first shade', None)
            other = pages.copied(folder.parent, self.store())
            with pages.at(other):
                T = quiet(pages.opened)[0]
                _, words = quiet(h.undo, T, step=2)
            np.testing.assert_array_equal(quiet(c.picture)[0], exported(other))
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
                quiet(h._ask, S, 'begin')
                quiet(h.record, S, {'vibrance': 20}, name='legs')
            S = quiet(pages.opened)[0]
            c = self.equal(S, folder)
            self.assertEqual([(s.name, s.by, s.ns) for s in S.steps().sheets[1:]], [('step 2', 'the person', [2]), ('legs', 'night agent', [1, 3])])
            self.assertRegex(repr(c), "'legs' is steps 1, 3, by night agent")

    def test_a_persons_undo_of_their_own(self):
        """The one named case: what no agent can part lies together in the next sheet that can be read, and is named there."""
        base = quiet(pages.export, pages.done('one', references(), 0))[0]
        for theirs, want in ((True, [('deeper and step 3', 'night agent and the person', [2, 3]), ('open', 'night agent', [5])]),
                             (False, [('deeper', 'night agent', [2]), ('more colour', 'night agent', [3]), ('open', 'night agent', [5])])):
            with self.subTest(between='a step of the person' if theirs else "agents' steps alone"), self.photograph('one', 0) as (S, folder):
                pages.slide(S, contrast=15.0)
                S = quiet(pages.opened)[0]
                quiet(h.record, S, {'exposure': -.2}, name='deeper')
                if theirs:
                    pages.slide(S, vibrance=20.0)
                else:
                    quiet(h.record, S, {'vibrance': 20}, name='more colour')
                pages.person(S, 'undo', number=1)
                S = quiet(pages.opened)[0]
                quiet(h.record, S, {'shadows': 10}, name='open')
                c = self.equal(S, folder)
                self.assertEqual([(s.name, s.by, s.ns) for s in S.steps().sheets[1:]], want)
                np.testing.assert_array_equal(self.panes(c)[steps.FIRST][1], base)
                self.assertIn(repr(want[0][0]), repr(c))
                if theirs:
                    with self.assertRaisesRegex(h.Refused, "person"):
                        c.pane('deeper and step 3', None)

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

    def test_every_row_that_asks_for_a_name_or_for_words_fails_with_it(self):
        def lazy(S, show='did', merges=()):
            return steps.Steps([], [steps.Leaf(S, steps.FIRST, upto=99, show='after')])
        for row in ('no_history', 'a_line_is_damaged_and_then_shut_out', 'a_file_of_the_history_is_gone', 'the_pixels_of_a_layer_are_gone',
                    'what_undo_refuses_the_page_refuses_in_its_words', 'a_layer_that_was_made_of_the_picture_beneath', 'a_layer_beyond_a_limit',
                    'a_step_without_pixels_is_named_as_what_it_is', 'merged_again', 'names', 'a_persons_step_between_two_lines_of_one',
                    'a_persons_undo_of_their_own'):
            with self.subTest(row):
                got = unittest.TestResult()
                with mock.patch.object(steps, 'of', lazy):
                    Unhealthy(f'test_{row}').run(got)
                self.assertEqual((got.testsRun, bool(got.failures or got.errors), got.skipped), (1, True, []), row)


PAPER = {'page': (100, 80)}


class Pile(unittest.TestCase):
    """Lines G, H and I: pages without a step. Where no program is named, what needs the photograph's dots is skipped. Each test has a store of its own: a page keeps the view that it had."""

    many = 0

    def setUp(self):
        Pile.many += 1
        self.enterContext(pages.at(Path(HOME.name) / f'pile-{Pile.many}'))

    def begun(self, **page):
        Pile.many += 1
        S = quiet(bench.stack, 'made')[0]
        return quiet(lambda: compose_call(S, f'pile {Pile.many}', **(page or PAPER)))[0]

    def plate(self):
        return quiet(pages.begun, 'plate', 0, pages.GROUPS['plate'])[0]

    def drawing(self, c):
        return quiet(c._drawn)[0][0]

    def only(self, c, drawing, names, k=None):
        return draw.page([m for p in drawing.parts if p.name in names for m in p.marks], drawing.size, k or c.dpi / 25.4, (0,) * 3, c._setting('faces', None))

    def cuts(self, c, drawing, rows, k=None):
        """Which sheets, cut out of the drawing where it says that they lie, are not that sheet alone on a flat page. What the threads and
        frames cover is left out of it."""
        k = k or c.dpi / 25.4
        W, H = (round(v * k) for v in c.size)
        whole = draw.page([m for p in drawing.parts for m in p.marks], drawing.size, k, (0,) * 3, c._setting('faces', None))
        round_ = np.zeros(whole.shape[:2], bool)
        for p in drawing.parts:
            if p.name in (apart.TIES, apart.FRAMES):
                x, y, a = draw.layer(p.marks, drawing.size, k)
                round_[y:y + a.shape[0], x:x + a.shape[1]] |= a[..., 3] > 0
        flat = apart.pressed(c, quiet(c._lay, k)[0][0], c._stand(c._read()))
        wrong, seen_ = [], 0
        for name, panes in rows:
            way = drawing.ways[name]
            x, y = way[2] * k, way[5] * k
            if abs(x - round(x)) > 1e-6 or abs(y - round(y)) > 1e-6:
                wrong.append(name)
                seen_ += W * H
                continue
            cut = np.s_[round(y):round(y) + H, round(x):round(x) + W]
            free = ~round_[cut]
            seen_ += free.sum()
            if (whole[cut] != self.only(c, flat, panes, k=k))[free].any():
                wrong.append(name)
        self.assertGreater(seen_, .9 * W * H * len(rows))
        return wrong

    def test_straight(self):
        c = self.plate()
        before, by_hand = json.loads(c.file.read_text('utf-8')), quiet(c.by_hand, Path(HOME.name) / 'flat.html')[0].read_bytes()
        bar = lambda: [line for line in repr(c).splitlines() if line.startswith("  'bar'")]
        flat_bar, flat_reach = bar(), self.reach(c, self.drawing(c), 'bar')
        c.apart = 1
        d = self.drawing(c)
        self.assertEqual([n for n, _ in d.sheets], ['beetle', 'names', 'title', 'below'])
        said = repr(c)
        step = float(apart.AIR * c.size[0])
        self.assertIn(f'{step:.4g} mm to the right from the one under it, and all of them have their true size', said)
        for i, (n, _) in enumerate(d.sheets):
            self.assertAlmostEqual(d.ways[n][2] - d.ways['beetle'][2], i * step, delta=.5 / K)
        self.assertEqual(self.cuts(c, d, d.sheets), [])
        self.assertEqual(bar(), flat_bar)
        self.assertAlmostEqual(self.reach(c, d, 'bar'), flat_reach, 9)
        x, y = d.ways['title'][2], d.ways['title'][5]

        def title(way):
            return d._replace(ways=d.ways | {'title': (1, 0, way[2], 0, 1, way[5])},
                              parts=[p._replace(marks=[p.marks[0]._replace(way=way)]) if p.name == 'title' else p for p in d.parts])
        self.assertEqual(self.cuts(c, title((1, 0, x, 0, 1, y)), d.sheets), [])
        self.assertEqual(self.cuts(c, title((.99, 0, x, 0, .99, y)), d.sheets), ['title'])                 # 1 in 100 smaller
        self.assertEqual(self.cuts(c, title((1, 0, x + .04, 0, 1, y)), d.sheets), ['title'])               # half a dot aside
        after = json.loads(c.file.read_text('utf-8'))
        for d_ in (before, after):
            d_['code'].pop('view', None)
        self.assertEqual(after, before)
        self.assertEqual(quiet(c.by_hand, Path(HOME.name) / 'apart.html')[0].read_bytes(), by_hand)
        c.apart = (0, 120)                          # more than the page is high: nearer, the next sheet would cover this one
        self.assertIn('120 mm down', repr(c))
        self.assertEqual(self.cuts(c, self.drawing(c), d.sheets), [])

    def test_straight_to_the_code(self):
        """0 codes off, on two pages and at two resolutions. The plant is how it was first built: the marks moved to their place, and drawn there."""
        for name, begin in self.two_pages().items():
            c = begin()
            c.apart = 1
            for dpi in (300, 254):
                with self.subTest(name, dpi=dpi):
                    k = dpi / 25.4
                    d = quiet(c._drawn, k)[0][0]
                    self.assertEqual(self.cuts(c, d, d.sheets, k), [])
                    old = d._replace(parts=[p._replace(marks=[apart.moved(m, p.marks[0].way[2], p.marks[0].way[5]) for m in p.marks[0].marks])
                                            if p.marks and isinstance(p.marks[0], MARKS.Sheet) else p for p in d.parts])
                    wrong = self.cuts(c, old, d.sheets, k)
                    print(f'{name} at {dpi} dots an inch: 0 codes off; as first built, wrong are {wrong}')
                    self.assertTrue(wrong)

    def two_pages(self):
        """{name: a function that begins it}: the plate, and the page that the bounds of test-bench-compose.py were made for."""
        compose_tests = other('test-bench-compose')
        its = compose_tests.Writers('test_a_pdf_is_the_page')
        self.addCleanup(its.doCleanups)
        self.enterContext(pages.at(compose_tests.HOME.name))
        its.setUp()
        self.programs = compose_tests, its
        return {'plate': self.plate, 'full': lambda: quiet(its.full)[0]}

    def exact(self, page):
        """A page as Pdfium draws it, 300 dots an inch to the dot. Its own `render` rounds the page up to whole dots and stretches it to fit: 2141.3
        dots become 2142, and what lies lowest is up to one dot off. Found by the reviewer: reviews/review-apart/twin_exact.py."""
        import ctypes
        import pypdfium2
        import pypdfium2.raw as raw
        k = 300 / 72
        w, high = (int(np.ceil(v * k)) for v in page.get_size())
        dots = pypdfium2.PdfBitmap.new_native(w, high, raw.FPDFBitmap_BGR)
        dots.fill_rect((255, 255, 255, 255), 0, 0, w, high)
        raw.FPDF_RenderPageBitmapWithMatrix(dots, page, ctypes.byref(raw.FS_MATRIX(k, 0, 0, k, 0, 0)), ctypes.byref(raw.FS_RECTF(0, 0, w, high)), raw.FPDF_ANNOT)
        return dots.to_numpy()[..., 2::-1].copy()

    def drawn_by(self, c, program, name):
        """The page as Pdfium draws its .pdf, or Edge its .svg."""
        import cv2
        tests, its = self.programs
        file = quiet(c.write, Path(HOME.name) / f'{name}.{"pdf" if program == "Pdfium" else "svg"}')[0]
        if program == 'Pdfium':
            return self.exact(its.pdf_page(file))
        size = quiet(c._drawn)[0][0].size
        wide, high = (int(np.ceil(v * K / 3.125)) for v in size)
        shot = file.with_suffix('.png')
        subprocess.run([tests.EDGE, *tests.QUIET, '--hide-scrollbars', '--force-color-profile=srgb', '--disable-lcd-text',
                        f'--user-data-dir={HOME.name}/edge', '--force-device-scale-factor=3.125', f'--window-size={wide},{high}',
                        f'--screenshot={shot}', file.as_uri()], capture_output=True, timeout=120)
        return cv2.imdecode(np.fromfile(shot, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]

    def test_the_turn_is_seen_by_other_programs(self):
        """Line H2: off at least twice as much against our picture 2 degrees off, to either side, as against our own. All pairs are printed."""
        begin = self.two_pages()
        tests, its = self.programs

        def off(a, b):
            high, wide = np.minimum(a.shape, b.shape)[:2]
            return its.off(a[:high, :wide], b[:high, :wide])
        low, twin = [], []
        for name in ('full', 'plate'):
            c = begin[name]()
            for turn, tilt in pages.SUMS:
                c.apart, c.turn, c.tilt = 1, turn, tilt
                ours = quiet(c.picture, 300)[0] / 257.
                drawn = {p: self.drawn_by(c, p, f'{name}-{turn}-{tilt}') for p in ('Pdfium', *(('Edge',) if tests.EDGE else ()))}
                own = {p: off(ours, a) for p, a in drawn.items()}
                for p, a in own.items():                                    # H's twin: the bounds of test-bench-compose.py, as they were
                    twin += [] if a < {'Pdfium': .0005, 'Edge': .0015}[p] else [(name, turn, tilt, p, a)]
                for side in (-2, 2):
                    c.turn = turn + side
                    aside = quiet(c.picture, 300)[0] / 257.
                    for p, a in drawn.items():
                        got = off(aside, a)
                        print(f'H2 {name} ({turn}, {tilt}) {p}: own {own[p]:.6f}, {side:+d} degrees {got:.6f}, {got / max(own[p], 1e-9):.1f} times')
                        low += [] if got >= 2 * own[p] else [(name, turn, tilt, p, side)]
                    if name == 'full' and side == 2 and turn == 52:         # a file written 2 degrees off and called the right one
                        false = self.drawn_by(c, 'Pdfium', 'called-the-right-one')
                        self.assertLess(off(aside, false), 2 * off(ours, false))
        self.assertEqual((low, twin), ([], []))
        if not tests.EDGE:
            self.skipTest('no Edge here: Pdfium alone')

    def dots(self, places, view):
        """A page of one square of 1 mm a sheet, 50 mm apart, seen so: the middle of each square in dots."""
        c = self.begun()
        for name, colour, (x, y) in places:
            quiet(c.pane, name, lambda g, x=x, y=y, colour=colour: g.area([(x - .5, y - .5), (x + .5, y - .5), (x + .5, y + .5), (x - .5, y + .5)], colour, 1))
        c.apart, c.turn, c.tilt = .5, *view
        return c, self.middles(quiet(c.picture)[0], [colour for _, colour, _ in places])

    def middles(self, a, colours):
        out = []
        for colour in colours:
            channel = ('#ff0000', '#00ff00', '#0000ff').index(colour)
            v = a.astype(float) / 65535
            w = np.clip(v[..., channel] - np.delete(v, channel, 2).max(-1) - .3, 0, None)
            y, x = np.mgrid[:a.shape[0], :a.shape[1]]
            self.assertGreater(w.sum(), 5)
            out.append(np.array([(x * w).sum(), (y * w).sum()]) / w.sum())
        return out

    def off_the_sum(self, view, drawn):
        of = {'red': '#ff0000', 'green': '#00ff00', 'blue': '#0000ff'}
        _, (red, green, blue) = self.dots([(n, of[n], at) for n, at in pages.DOTS], drawn)
        return max(np.abs(p - red - np.multiply(want, K)).max() for p, want in zip((green, blue), pages.SUMS[view]))

    def test_turned_as_the_sum_on_paper_says(self):
        for view in pages.SUMS:
            with self.subTest(view):
                self.assertLessEqual(self.off_the_sum(view, view), 1)
                self.assertGreater(self.off_the_sum(view, (view[0] + 2, view[1])), 1)

    def test_left_and_right_are_mirrors(self):
        rows = [('low', '#ff0000', (50, 15)), ('middle', '#00ff00', (50, 60)), ('high', '#0000ff', (50, 40))]
        (_, a), (_, b) = self.dots(rows, (30, 0)), self.dots(rows, (-30, 0))
        for i in (1, 2):
            np.testing.assert_allclose((a[i] - a[0]) * (-1, 1), b[i] - b[0], atol=1)
            self.assertGreater(abs(a[i] - a[0])[0], 100)

    def test_the_nearer_sheet_hides_the_farther(self):
        for turn in (25, -25):
            c = self.begun()
            for name, colour in (('low', '#ff0000'), ('high', '#0000ff')):
                quiet(c.pane, name, lambda g, colour=colour: g.area([(0, 0), (100, 0), (100, 80), (0, 80)], colour, 1))
            c.apart, c.turn = .2, turn
            d = self.drawing(c)
            both = [np.array([apart.go(d.ways[n], *p) for p in ((0, 0), (100, 80))]) for n in ('low', 'high')]
            lo, hi = np.max([b.min(0) for b in both], 0), np.min([b.max(0) for b in both], 0)
            self.assertTrue((hi - lo > 10).all())
            x, y = np.round((lo + hi) / 2 * K).astype(int)
            np.testing.assert_array_equal(quiet(c.picture)[0][y, x], (0, 0, 65535))
            other = d._replace(parts=[d.parts[0], d.parts[2], d.parts[1], d.parts[3]])                 # drawn the other way round
            np.testing.assert_array_equal(quiet(c._dots, other, K)[0][y, x], (65535, 0, 0))

    def test_nothing_turned_is_straight(self):
        c = self.plate()
        c.apart = 1
        want = quiet(c.picture)[0]
        c.turn, c.tilt = 40, 10
        self.assertNotEqual(quiet(c.picture)[0].shape, want.shape)
        c.turn = c.tilt = 0
        np.testing.assert_array_equal(quiet(c.picture)[0], want)

    def test_a_bar_is_shortened_with_its_picture(self):
        for view in pages.SUMS:
            c = self.begun(page=(120, 110))
            quiet(c.pane, 'beetle', c.S, box=(30, 6, 60, 90), group='one')
            quiet(c.bar, on='beetle', box=(30, 100), group='one')
            reach = lambda d, name: self.reach(c, d, name)
            quiet(c.pane, 'along', lambda g: g.line([(30, 50), (90, 50)], .4, '#ffffff'), group='one')
            flat = {n: reach(self.drawing(c), n) for n in ('bar', 'along')}
            c.apart, c.turn, c.tilt = 1, *view
            d = self.drawing(c)
            short = {n: reach(d, n) / flat[n] for n in ('bar', 'along')}
            with self.subTest(view):
                if view[0]:                         # tilted alone, what lies across is as long as it was
                    self.assertLess(short['along'], .999)
                self.assertAlmostEqual(short['bar'] / short['along'], 1, delta=1 / 200)
                words = ' '.join(m.text for p in d.parts if p.name == apart.TIES for m in p.marks if hasattr(m, 'text')).replace('\n', ' ')
                self.assertIn('true along itself only', words)
                self.assertEqual(repr(c).count('no depth of the animal'), 1)

    def reach(self, c, d, name):
        """From end to end of the longest line that a pane draws, in mm: of a bar that is its length, and not its end marks."""
        out = []

        def walk(marks, way=(1, 0, 0, 0, 1, 0)):
            for m in marks:
                if isinstance(m, MARKS.Sheet):
                    walk(m.marks, m.way)
                elif hasattr(m, 'points'):
                    p, q = (np.array(apart.go(way, *m.points[i])) for i in (0, -1))
                    out.append(float(np.hypot(*(p - q))))
        walk([m for p in d.parts if p.name == name for m in p.marks])
        return max(out)

    def test_other_programs_draw_the_turned_page(self):
        """Line H's twin on full(). On the plate it is asked in the test of H2, which draws both pages in all three views."""
        compose_tests = other('test-bench-compose')
        case = compose_tests.Vectors if hasattr(compose_tests, 'Vectors') else next(
            v for v in vars(compose_tests).values() if isinstance(v, type) and hasattr(v, 'pdf_page'))
        it = case('test_a_pdf_is_the_page')
        self.addCleanup(it.doCleanups)
        self.enterContext(pages.at(compose_tests.HOME.name))
        it.setUp()
        c = it.full()                               # the page that those bounds were made for
        c.apart, c.turn, c.tilt = 1, 52, 8
        ours = quiet(c.picture, 300)[0] / 257.
        view = it.pdf_page(quiet(c.write, Path(HOME.name) / 'turned.pdf')[0])
        drawn = self.exact(view)
        same = lambda a: a[:ours.shape[0], :ours.shape[1]]
        self.assertLessEqual(np.abs(np.subtract(drawn.shape, ours.shape)).max(), 1)
        size = np.minimum(drawn.shape, ours.shape)[:2]
        cut = np.s_[:size[0], :size[1]]
        self.assertLess(it.off(ours[cut], same(drawn)[cut]), .0005)
        c.turn = 54
        moved = quiet(c.picture, 300)[0] / 257.
        size = np.minimum(size, moved.shape[:2])
        cut = np.s_[:size[0], :size[1]]
        self.assertGreater(it.off(moved[cut], drawn[cut]), .001)
        c.turn = 52
        if compose_tests.EDGE is None:
            self.skipTest('no Edge here: the turned SVG was not looked at')
        import cv2
        file, shot = quiet(c.write, Path(HOME.name) / 'turned.svg')[0], Path(HOME.name) / 'turned-shot.png'
        high, wide = (int(np.ceil(v / 3.125)) for v in ours.shape[:2])
        subprocess.run([compose_tests.EDGE, *compose_tests.QUIET, '--hide-scrollbars', '--force-color-profile=srgb', '--disable-lcd-text',
                        f'--user-data-dir={HOME.name}/edge', '--force-device-scale-factor=3.125', f'--window-size={wide},{high}',
                        f'--screenshot={shot}', file.as_uri()], capture_output=True, timeout=120)
        drawn = cv2.imdecode(np.fromfile(shot, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]
        size = np.minimum(drawn.shape, ours.shape)[:2]
        self.assertGreaterEqual(size.min(), min(ours.shape[:2]) - 3)
        cut = np.s_[:size[0], :size[1]]
        self.assertLess(it.off(ours[cut], drawn[cut]), .0015)
        size = np.minimum(size, moved.shape[:2])
        cut = np.s_[:size[0], :size[1]]
        self.assertGreater(it.off(moved[cut], drawn[cut]), .003)

    def test_what_runs_over_a_sheet_is_cut_there(self):
        """In every kind of file, as at the edge of a page that lies flat."""
        import pypdfium2
        import xml.etree.ElementTree as ET
        c = quiet(pages.begun, 'pale')[0]
        c.apart = 1
        d = self.drawing(c)
        x, y = d.ways['long'][2] + c.size[0] + 1, d.ways['long'][5]
        beyond = np.s_[round((y + 35) * K):round((y + 60) * K), round(x * K):]
        ours = quiet(c.picture)[0][beyond]
        self.assertGreater(ours.shape[1], 50)
        self.assertEqual(len(np.unique(ours.reshape(-1, 3), axis=0)), 1)
        made = pypdfium2.PdfDocument(quiet(c.write, Path(HOME.name) / 'over.pdf')[0])
        self.addCleanup(made.close)
        self.assertEqual(len(np.unique(made[0].render(scale=300 / 72).to_numpy()[beyond].reshape(-1, 3), axis=0)), 1)
        root = ET.parse(quiet(c.write, Path(HOME.name) / 'over.svg')[0]).getroot()
        turned = [g for g in root.iter('{http://www.w3.org/2000/svg}g') if g.get('transform')]
        self.assertEqual({g.get('clip-path') for g in turned}, {'url(#sheet)'})
        # Must fail: the same words where no sheet cuts them.
        free = d._replace(parts=[p._replace(marks=[p.marks[0]._replace(size=(400, 110))]) if p.name == 'long' else p for p in d.parts])
        self.assertGreater(len(np.unique(quiet(c._dots, free, K)[0][beyond].reshape(-1, 3), axis=0)), 1)

    # ---- line I ----

    def threads(self, d):
        """{the name of a thread: its two ends in mm}."""
        return {m.key: m.points for p in d.parts if p.name == apart.TIES for m in p.marks if hasattr(m, 'points')}

    def test_threads(self):
        for view in ((0, 0), (52, 8)):
            with self.subTest(view):
                c = self.plate()
                flat = {n: c.at('beetle', *at) for n, at in (('mirror', (380, 420)), ('pit', (180, 430)), ('species', (300, 640)))}
                c.apart, c.turn, c.tilt = 1, *view
                d = self.drawing(c)
                got = self.threads(d)
                for n, at in flat.items():
                    ends = got[f'{n} to beetle']
                    np.testing.assert_allclose(ends[0], apart.go(d.ways['names'], *at), atol=1 / K)
                    np.testing.assert_allclose(ends[1], apart.go(d.ways['beetle'], *at), atol=1 / K)
                ties = next(p for p in d.parts if p.name == apart.TIES)
                x, y, a = draw.layer(ties.marks, d.size, K)
                end = np.round(np.multiply(got['mirror to beetle'][1], K) - (x, y)).astype(int)
                r, s = np.maximum(end[::-1] - 14, 0), end[::-1] + 15
                self.assertGreater(a[r[0]:s[0], r[1]:s[1], 3].max(), 0)                                          # and it is drawn there
                names = {m.key: m.text for m in ties.marks if hasattr(m, 'text') and m.key}
                self.assertLessEqual({n for n, _ in d.sheets}, set(names))
        c = self.begun(page=(120, 110))
        quiet(c.pane, 'beetle', c.S, box=(5, 5, 50, 75))
        quiet(c.pane, 'other', 'theirs' if 'theirs' in str(c.S.renders) else c.S, box=(62, 5, 50, 75))
        quiet(c.pane, 'mirror', 'mirror', on='other', at=(380, 420))
        c.apart = 1
        d = self.drawing(c)
        ends = self.threads(d)
        self.assertIn('mirror to other', ends)
        self.assertGreater(np.abs(np.subtract(ends['mirror to other'][1], apart.go(d.ways['beetle'], *c.at('beetle', 380, 420)))).max(), 1 / K)

    def test_a_detail_is_tied_by_its_corners(self):
        c = quiet(pages.begun, 'detail')[0]
        corners = [c.at('beetle', *p) for p in ((280, 320), (480, 520))]
        c.apart = 1
        d = self.drawing(c)
        ends = [m.points for p in d.parts if p.name == apart.TIES for m in p.marks if getattr(m, 'key', '') == 'eye to beetle']
        self.assertEqual(len(ends), 2)
        for e, here, there in zip(ends, ((75, 5), (115, 45)), corners):
            np.testing.assert_allclose(e[0], apart.go(d.ways['eye'], *here), atol=1 / K)
            np.testing.assert_allclose(e[1], apart.go(d.ways['beetle'], *there), atol=1 / K)

    def test_a_pane_that_is_off_has_no_thread(self):
        c = self.plate()
        c.apart = 1
        quiet(c.pane, 'mirror', None)
        self.assertEqual({n for n in self.threads(self.drawing(c)) if ' to beetle' in n}, {'pit to beetle', 'species to beetle'})
        c = self.plate()
        c.apart = 1
        quiet(c.pane, 'beetle', None)
        self.assertFalse([n for n in self.threads(self.drawing(c)) if ' to beetle' in n])
        self.assertRegex(repr(c), "'mirror' hangs on 'beetle', which is not on the page")


K = 300 / 25.4


def other(name):
    """Another file of tests as a module: its measures are used here, and its bounds."""
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    before = os.environ.get('BENCH_STORE')
    spec.loader.exec_module(module)
    os.environ['BENCH_STORE'] = before
    return module


class Shown(Of):
    """Line D, what `show=` lays."""

    def test_what_a_sheet_shows(self):
        R = self.after('one')
        with self.photograph('one') as (S, _):
            for show in ('mask', 'did'):
                c = self.page(S, show=show, name=show)
                c.apart = 1
                k = c.dpi / 25.4
                d = quiet(c._drawn, k)[0][0]
                for i, (name, *_) in enumerate(pages.SHEETS['one']):
                    x, y, a = draw.layer(next(p.marks for p in d.parts if p.name == name), d.size, k)
                    way = d.ways[name]
                    ox, oy = round(way[2] * k), round(way[5] * k)
                    there = differ(R[i], R[i + 1])
                    rows, columns = np.nonzero(there)
                    self.assertEqual(int((a[..., 3] > 0).sum()), len(rows))
                    self.assertTrue((a[rows + oy - y, columns + ox - x, 3] > 0).all())                    # these and no other
                    if show == 'mask':
                        self.assertTrue((a[rows + oy - y, columns + ox - x] == 65535).all())

    ROWS = ("import json, sys, warnings; sys.path.insert(0, sys.argv[1])\nfrom bench import stack\nfrom bench.history import Kept, marks_of\n"
            "with warnings.catch_warnings(record=True) as told:\n    warnings.simplefilter('always')\n    S = stack('made with settings', author='night agent')\n"
            "    rows, said = Kept.steps(S), marks_of(S)\n"
            "print('\\n' + json.dumps([[vars(r) for r in rows], list(said), vars(said), [str(w.message) for w in told]], default=str))\n")

    def rows(self, scripts, store):
        """What the history's own `steps` and `marks_of` say of a photograph, asked by the bench of one tree in a process of its own."""
        run = subprocess.run([sys.executable, '-c', self.ROWS, str(scripts)], env=dict(os.environ, BENCH_STORE=str(store)), capture_output=True, text=True,
                             encoding='utf-8')
        self.assertEqual(run.returncode, 0, run.stderr[-800:])
        return json.loads(run.stdout.splitlines()[-1])

    def test_the_historys_own_steps_are_mains(self):
        if not os.environ.get('APART_MAIN'):
            self.skipTest('NOT RUN: name the scripts/ of main in APART_MAIN')
        store = pages.copied(pages.done('one', references()), self.store())
        ours, mains = (self.rows(scripts, store) for scripts in (HERE, os.environ['APART_MAIN']))
        self.assertEqual(ours, mains)
        self.assertTrue(ours[0] and ours[1])
        with pages.at(store):                                                       # one step fewer is seen
            pages.undone(quiet(pages.opened)[0])
        self.assertNotEqual(self.rows(HERE, store), mains)


class Merges(Of):
    """Line M."""

    def reference(self, store, how, name, master):
        """The export of a copy, with that render as its master."""
        to = self.store()
        if name == 'made with settings':            # its folder alone: the bench's notes name a master by where it lies
            pages.copied(store, to)
        else:
            shutil.copytree(store, to)
        return exported(to, how, name=name, master=master)

    def held(self, S, store, how, on, steps_):
        import tifffile
        files = {bench.photograph.label(p, S): tifffile.imread(p) for p in S.renders}
        self.assertGreater(int((files['layer-off'] != files[on]).any(-1).sum()), 0)
        want, without = self.reference(store, how, S.name, on), self.reference(store, how, S.name, 'layer-off')
        self.assertTrue(differ(want, without).any())
        c = quiet(lambda: compose_call(S, 'merges', S.steps(merges=['layer-off', on])))[0]
        kept = self.panes(c)
        names = list(kept)
        self.assertEqual(names, ['merge: layer-off', f'merge: {on}', *steps_])
        np.testing.assert_array_equal(quiet(c.picture)[0], want)
        said = repr(c)
        self.assertIn('STREHL_GLINT_LAYER=off', said)
        self.assertIn('STREHL_GLINT_LAYER_RING=layer', said)
        self.assertTrue(differ(self.laid(kept, [n for n in names if n != names[1]]), want).any())          # that sheet left out by hand
        quiet(c.pane, names[1], None)
        np.testing.assert_array_equal(quiet(c.picture)[0], without)
        if steps_:                                  # the panes above kept as they were
            self.assertTrue(differ(self.laid(kept, [n for n in names if n != names[1]]), without).any())
        else:
            np.testing.assert_array_equal(kept[names[0]][1], without)
        c = quiet(lambda: compose_call(S, 'nobody', S.steps(merges=['nobody-knows', on])))[0]
        self.assertRegex(repr(c), "'merge: nobody-knows' is .*nobody knows with which switches")

    def test_no_folder_of_this_pc_stands_in_a_layered_file(self):
        """The record of a render names a file, in a folder with a space."""
        store = self.store()
        with pages.at(store):
            S = quiet(bench.stack, 'made')[0]
            note = Path(S.master).parent / 'run.json'
            kept = json.loads(note.read_text('utf-8')) if note.is_file() else {}
            kept |= {'master_sha256': bench.photograph.fingerprint(S.master), 'set': {'STREHL_GLINT_LAYER': 'off', 'STREHL_MADE_UP': r'C:\Odd Users\my maps\x.tif'}}
            note.write_text(json.dumps(kept), 'utf-8')
            on = bench.photograph.label(S.master, S)
            c = quiet(lambda: compose_call(S, 'merges', S.steps(merges=[on])))[0]
            f = quiet(c.write, Path(HOME.name) / 'merges.psd')[0]
            what = next(r['what'] for r in quiet(bench.panes, f)[0].table['layers'] if r['name'].startswith('merge'))
            self.assertIn('STREHL_GLINT_LAYER=off', what)
            for word in ('Odd Users', 'my maps', 'x.tif'):
                self.assertNotIn(word.encode(), f.read_bytes())

    def test_a_label_of_ones_own_keeps_the_folders_name_at_home(self):
        """A render that is called `master` is named by its folder, on the page and in the file; a label of one's own takes both away."""
        with pages.at(self.store()):
            S = quiet(bench.stack, 'made')[0]
            renders = Path(S.master).parents[1]
            shutil.copytree(renders / 'layer-off', renders / 'Zq-verborgen')
            S = quiet(bench.stack, 'made')[0]
            S.master = 'layer-on'
            words = ['Zq-verborgen', 'layer-on']
            for own in (False, True):
                its = S.steps(merges=['Zq-verborgen'])
                if own:
                    for sheet, name in zip(its.sheets, ('the old switch', 'the new switch')):
                        sheet.name = name
                for apart_ in (0, 1):
                    with self.subTest(own=own, apart=apart_):
                        c = quiet(lambda: compose_call(S, f'labels {own} {apart_}', its))[0]
                        c.apart = apart_
                        f = quiet(c.write, Path(HOME.name) / f'labels-{own}-{apart_}.psd')[0]
                        there = f.read_bytes()
                        found = [w for w in words if any(w.encode(form) in there for form in ('utf-8', 'utf-16-be', 'utf-16-le'))]
                        self.assertEqual(found, [] if own else words)
                        names = [q.name for q in quiet(bench.panes, f)[0]]
                        self.assertEqual([n for n in ('the old switch', 'the new switch') if n in names], ['the old switch', 'the new switch'] if own else [])

    def test_a_switch_of_the_merge(self):
        store = self.store()
        with pages.at(store):
            self.held(quiet(bench.stack, 'made', author=pages.AGENT)[0], store, 'the settings file', 'layer-on', [])

    def test_a_switch_of_the_merge_under_steps(self):
        with self.photograph('one') as (S, folder):
            of = folder.parent / 'its-renders'
            quiet(bench.small.made, of)
            for name in ('layer-off', 'nobody-knows'):
                shutil.copytree(of / name, folder / name)
            shutil.copyfile(of / 'layer-on' / 'run.json', folder / 'run.json')
            shutil.rmtree(of)
            S = quiet(pages.opened)[0]
            S.master = str(folder / 'master.tiff')
            self.held(S, folder.parent, 'the history', bench.photograph.label(S.master, S), [n for n, *_ in pages.SHEETS['one']])

    def test_a_render_of_another_size(self):
        import tifffile
        with pages.at(self.store()):
            S = quiet(bench.stack, 'made')[0]
            file = next(p for p in S.renders if p.parent.name == 'nobody-knows')
            a = tifffile.imread(file)
            file.unlink()
            bench.small.write(file, a[:-10] / np.float32(65535))
            S = quiet(bench.stack, 'made')[0]
            with self.assertRaisesRegex(ValueError, 'do not lie over each other'):
                S.steps(merges=['nobody-knows'])


class Over(Of):
    """Line N."""

    def copy(self, folder):
        return pages.copied(folder.parent, self.store())

    def test_what_was_off_is_taken_back(self):
        for off in (['calm skin'], ['deeper', 'dim spot']):
            with self.subTest(off=off), self.photograph('one') as (S, folder):
                c = self.page(S)
                before = seen(folder)
                quiet(c.take_over)
                self.assertEqual(seen(folder), before)                      # nothing is off, and not a byte is written
                for n in off:
                    quiet(c.pane, n, None)
                want = quiet(c.picture)[0]
                self.assertEqual(seen(folder), before)
                self.assertTrue(differ(exported(self.copy(folder)), want).any())
                lines, said = quiet(c.take_over)
                self.assertEqual(len(lines), len(off))
                for n in lines:
                    self.assertIn(f'undo(S, step={n})', said)
                np.testing.assert_array_equal(exported(self.copy(folder)), want)
                np.testing.assert_array_equal(quiet(c.picture)[0], want)
                S = quiet(pages.opened)[0]
                for n in reversed(lines):
                    quiet(h.undo, S, step=n)
                np.testing.assert_array_equal(exported(self.copy(folder)), quiet(pages.export, pages.done('one', references()))[0])

    def held(self, S, folder):
        """Two steps off on a page, and then a hold in the way of the second to be taken back."""
        c = self.page(S)
        for n in ('calm skin', 'dim spot'):
            quiet(c.pane, n, None)
        quiet(pages.person, S, 'hold', place=h._place(S, (300, 620, 20, 20)), name='the skin')
        return c

    def test_all_or_none(self):
        with self.photograph('one') as (S, folder):
            c = self.held(S, folder)
            was, stands = exported(self.copy(folder)), [r.n for r in S.steps()]
            settings = (folder / 'master.strehl-edits.json').read_bytes()
            with self.assertRaisesRegex(h.Refused, 'Nothing was taken back'):
                quiet(c.take_over)
            self.assertEqual([r.n for r in S.steps()], stands)
            self.assertEqual((folder / 'master.strehl-edits.json').read_bytes(), settings)
            np.testing.assert_array_equal(exported(self.copy(folder)), was)
            # Somebody comes between the look and the second: what went before comes back, and its lines are told.
            with mock.patch.object(steps, 'refused', lambda *a: None):
                with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(h.Refused):
                    c.take_over()
            self.assertRegex(out.getvalue(), r'Lines? \d+ w.*written before one was refused')
            self.assertEqual([r.n for r in S.steps()], stands)
            np.testing.assert_array_equal(exported(self.copy(folder)), was)

    def test_a_build_that_stops_after_the_first_is_seen(self):
        def first_only(page, why):
            S = page.S
            for n in reversed(steps.switched_off(page._stand(page._read()))):
                h.undo(S, step=n)
        with self.photograph('one') as (S, folder):
            c = self.held(S, folder)
            stands = [r.n for r in S.steps()]
            with mock.patch.object(steps, 'taken_over', first_only), self.assertRaises(h.Refused):
                quiet(c.take_over)
            self.assertNotEqual([r.n for r in S.steps()], stands)

    def test_the_photograph_has_changed_since(self):
        with self.photograph('one') as (S, folder):
            c = self.page(S)
            quiet(c.pane, 'calm skin', None)
            quiet(h.record, S, {'contrast': 5}, name='meanwhile')
            before = seen(folder)
            with self.assertRaisesRegex(ValueError, 'Look again'):
                quiet(c.take_over)
            self.assertEqual(seen(folder), before)


REGION = {'id': 'there', 'name': 'there', 'note': '', 'feather': .2, 'enabled': True, 'adjustments': {'exposure': .8},
          'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}}


class WithoutSettings(Of):
    """A photograph that names no settings file: its history lies in the bench's own folder and says at which place it was begun."""

    STEPS = [('deeper', {'exposure': -.3}), ('relief', {'relief': .8}), ('contrast', {'contrast': 20.0})]

    @contextlib.contextmanager
    def plain(self, without=None):
        """(S, its store): the steps recorded one by one, and one of them really taken back."""
        from bench import stack
        from bench.history import record, undo
        store = self.store()
        store.mkdir()
        with pages.at(store):
            S, _ = quiet(stack, 'made', author=pages.AGENT)
            for name, settings in self.STEPS:
                quiet(record, S, settings, name=name)
            if without:
                quiet(undo, S, step=without, why='a test')
            yield S, store

    def test_a_step_is_switched_off_as_undo_takes_it_back(self):
        with self.plain() as (S, store):
            self.assertIsNone(S.settings_file, 'this photograph is to have no settings file')
            c = self.page(S)
            a = {None: quiet(c.picture)[0]}
            before = (S.folder / 'photograph.strehl-history.jsonl').read_bytes()
            for name, _ in self.STEPS:
                c = self.page(S, name=f'without {name}')
                quiet(c.pane, name, None)
                a[name] = quiet(c.picture)[0]
            self.assertEqual((S.folder / 'photograph.strehl-history.jsonl').read_bytes(), before)
        for name in a:
            with self.subTest(off=name), self.plain(name) as (_, store):
                R = exported(store, name='made')
                self.assertEqual(int(differ(a[name], R).sum()), 0)
                if name:
                    self.assertGreater(int(differ(a[None], R).sum()), 0)

    def test_a_history_that_was_carried_to_another_place_is_still_refused(self):
        with self.plain() as (S, store):
            lines = (S.folder / 'photograph.strehl-history.jsonl').read_bytes()
        from bench import stack
        other = self.store()
        other.mkdir()
        with pages.at(other):
            S, _ = quiet(stack, 'made', author=pages.AGENT)
            (S.folder / 'photograph.strehl-history.jsonl').write_bytes(lines)
            with self.assertRaisesRegex(ValueError, 'begun in another place'):
                S.steps()


if __name__ == '__main__':
    unittest.main()
