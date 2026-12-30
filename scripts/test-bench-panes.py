"""A file with layers: does a second program find the same layers in it, does it say what was changed, and does it tell nothing?

Run: python scripts/test-bench-panes.py. No capture, some 300 MB among the temporary files. What needs the steps of a photograph asks for
BENCH_PROGRAM and BENCH_HISTORY and is skipped without them, and says so. The lines C, D, E, F and J that are held here, and the six pages,
stand in experiments/agent-toolbox-build/apart/. APART_MAIN names the folder scripts/ of main's tree, whose own drawing the pages are held
against; without it this tree draws both, and line D says little.

`strange` reads such a file by the published layout and shares nothing with the bench: no line of it, and no import.
"""
import contextlib
import hashlib
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import warnings
import zlib

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')
os.environ['SOURCE_DATE_EPOCH'] = '1798500000'          # a typeface that is packed into an .svg or .pdf carries the second in which that was done

import numpy as np                                                              # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
HOME = tempfile.TemporaryDirectory(prefix='bench-panes-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
os.environ['BENCH_STORE'] = str(Path(HOME.name) / 'store')
Path(os.environ['BENCH_STORE']).mkdir()
os.environ.pop('BENCH_LOCKS', None)
import bench                                                                    # noqa: E402
from bench import apart, history as h, psd                                             # noqa: E402

panes = sys.modules['bench.panes']                     # bench.panes is the call

RECORD = HERE.parent / 'experiments' / 'agent-toolbox-build' / 'apart'
_spec = importlib.util.spec_from_file_location('apart_pages', RECORD / 'pages.py')
pages = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pages)
pages.without_an_engine()
PROGRAM = os.environ.get('BENCH_PROGRAM')
HISTORY = os.environ.get('BENCH_HISTORY') or str(Path(PROGRAM or 'none').with_name('strehl-history.exe'))
LIVE = bool(PROGRAM) and Path(HISTORY).is_file()
needs_engine = unittest.skipUnless(PROGRAM, pages.NO_ENGINE)     # BENCH_PROGRAM: for what a program of its own draws
ANY = 'detail' if PROGRAM else 'drawing'                # where any page will do, one that shows no photograph needs no engine
K = 300 / 25.4
OWN = {'the page itself'}


def quiet(f, *given, **named):
    with contextlib.redirect_stdout(io.StringIO()) as out, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        got = f(*given, **named)
    return got, out.getvalue()


# ---- the strange reader ------------------------------------------------------------------------------------

def _runs(b, n):
    out, i = b'', 0
    while len(out) < n:
        c = b[i]
        if c < 128:
            out, i = out + b[i + 1:i + 2 + c], i + 2 + c
        else:
            out, i = out + b[i + 1:i + 2] * (257 - c if c > 128 else 0), i + (2 if c > 128 else 1)
    assert len(out) == n, (len(out), n)
    return out


def strange(path):
    """{'size', 'bits', 'flat', 'layers': [(name, folder, (x, y, w, h), dots [h, w, 4])], the lowest first, 'xmp'}."""
    b = Path(path).read_bytes()
    big = b[4:6] == b'\0\2'
    assert b[:4] == b'8BPS' and b[4:6] in (b'\0\1', b'\0\2')
    many, H, W, bits, mode = struct.unpack('>HIIHH', b[12:26])
    assert (many, mode) == (3, 3)
    kind, each = ('>u2', 2) if bits == 16 else ('>u1', 1)
    word = lambda i, n: int.from_bytes(b[i:i + n], 'big')
    wide = 8 if big else 4
    i = 26 + 4 + word(26, 4)
    notes, stop = {}, i + 4 + word(i, 4)
    i += 4
    while i < stop:
        number, name = word(i + 4, 2), b[i + 6]
        i += 6 + (name + 1 + (name + 1) % 2)
        n = word(i, 4)
        notes[number] = b[i + 4:i + 4 + n]
        i += 4 + n + n % 2
    after = stop + wide + word(stop, wide)
    i = stop + wide
    n = word(i, wide)
    if not n:                                       # 16 bits: no layers here, no mask for all, then a block with a key
        i += wide
        i += 4 + word(i, 4)
        assert b[i:i + 8] == b'8BIMLr16', b[i:i + 8]
        n = word(i + 8, wide)
        i += 8
    i += wide
    assert n % 2 == 0
    records, how_many, i = [], abs(struct.unpack('>h', b[i:i + 2])[0]), i + 2
    for _ in range(how_many):
        y0, x0, y1, x1, c = struct.unpack('>4iH', b[i:i + 18])
        i += 18
        channels = [(struct.unpack('>h', b[i + j * (2 + wide):][:2])[0], word(i + j * (2 + wide) + 2, wide)) for j in range(c)]
        i += c * (2 + wide)
        assert b[i:i + 8] == b'8BIMnorm' and b[i + 8] == 255 and b[i + 9] == 0
        j, end = i + 16, i + 16 + word(i + 12, 4)
        j += 4 + word(j, 4)
        j += 4 + word(j, 4)
        j += (b[j] + 1 + 3) // 4 * 4
        name, folder = None, 0
        while j < end:
            assert b[j:j + 4] == b'8BIM'
            key, m = b[j + 4:j + 8], word(j + 8, 4)
            assert m % 2 == 0
            if key == b'luni':
                name = b[j + 16:j + 16 + 2 * word(j + 12, 4)].decode('utf-16-be')
            if key == b'lsct':
                folder = word(j + 12, 4)
            j += 12 + m
        assert j == end
        records.append((name, folder, (x0, y0, x1 - x0, y1 - y0), channels))
        i = end
    layers, folders = [], []
    for name, folder, (x, y, w, high), channels in records:
        dots = np.zeros((high, w, 4), np.uint16 if each == 2 else np.uint8)
        for c, n in channels:
            if high and w:
                assert b[i:i + 2] == b'\0\1'
                size = 4 if big else 2
                long = [word(i + 2 + size * r, size) for r in range(high)]
                j = i + 2 + size * high
                for r, m in enumerate(long):
                    dots[r, :, c] = np.frombuffer(_runs(b[j:j + m], w * each), kind)
                    j += m
                assert j in (i + n, i + n - 1)      # the last byte only makes it even
            i += n
        layers.append([name, folder, (x, y, w, high), dots])
    out = []
    for name, folder, place, dots in reversed(layers):
        if folder == 1:
            folders.append(name)
        elif folder == 3:
            folders.pop()
        else:
            out.append((name, '/'.join(folders) or None, place, dots))
    assert not folders
    assert b[after:after + 2] == b'\0\0'
    flat = np.moveaxis(np.frombuffer(b[after + 2:], kind).reshape(3, H, W), 0, 2)
    return {'size': (W, H), 'bits': bits, 'flat': flat.astype(np.uint16 if each == 2 else np.uint8), 'layers': out[::-1], 'xmp': notes.get(1060, b''),
            'dots': struct.unpack('>I', notes[1005][:4])[0] / 65536}


def laid(got, on=0):
    """All layers over each other, as a program lays them that reckons in codes. They begin on black, or on a grey, `on` of 1."""
    W, H = got['size']
    top = (1 << got['bits']) - 1
    out = np.full((H, W, 3), on * top, np.float64)
    for _, _, (x, y, w, high), dots in got['layers']:
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + high, H)
        if x0 < x1 and y0 < y1:
            a = dots[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float64)
            out[y0:y1, x0:x1] += (a[..., :3] - out[y0:y1, x0:x1]) * a[..., 3:] / top
    return out


# ---- the six pages, once for all -----------------------------------------------------------------------------

_pages, _files, _mains = {}, {}, {}


def page(name):
    if name not in _pages:
        _pages[name] = quiet(pages.begun, name, 0, pages.GROUPS[name])[0]
    return _pages[name]


def file(name, kind='psd', bits=16):
    key = name, kind, bits
    if key not in _files:
        _files[key] = quiet(page(name).write, Path(HOME.name) / f'{name}-{bits}.{kind}', bits=bits)[0]
    return _files[key]


def own_store(test):
    """A page of the six that a test changes, or that has no groups, lies in a store of its own: the others are held against theirs."""
    own_store.many = getattr(own_store, 'many', 0) + 1
    test.enterContext(pages.at(Path(HOME.name) / f'own-{own_store.many}'))


def main_has(name, by='0'):
    """The folder with that page as main's bench draws it."""
    if (name, by) not in _mains:
        if not PROGRAM and name != 'drawing':
            raise unittest.SkipTest(pages.NO_ENGINE)
        folder = Path(HOME.name) / f'main-{name}-{by}'
        folder.mkdir()
        run = subprocess.run([sys.executable, str(RECORD / 'pages.py'), '--page', name, str(folder), by], capture_output=True, text=True, encoding='utf-8')
        if run.returncode:
            raise AssertionError(run.stderr[-900:])
        _mains[name, by] = folder
    return _mains[name, by]


def eight(a):
    return ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)


def shot(a, k=K):
    return a if a is None else tuple(v * k for v in a)


class Second(unittest.TestCase):
    """Line C."""

    def test_the_flat_picture_by_pillow_and_by_ffmpeg(self):
        from PIL import Image
        ffmpeg = shutil.which('ffmpeg')
        for name in pages.SIX:
            with self.subTest(name):
                want = quiet(page(name).picture)[0]
                with Image.open(file(name, bits=8)) as im:
                    self.assertEqual((im.format, im.mode), ('PSD', 'RGB'))
                    np.testing.assert_array_equal(np.array(im), eight(want))
                np.testing.assert_array_equal(strange(file(name))['flat'], want)
                if ffmpeg:
                    run = subprocess.run([ffmpeg, '-v', 'error', '-i', str(file(name)), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-'],
                                         capture_output=True)
                    self.assertEqual(run.returncode, 0, run.stderr[-300:])
                    np.testing.assert_array_equal(np.frombuffer(run.stdout, '<u2').reshape(want.shape), want)
        if not ffmpeg:
            self.skipTest('no ffmpeg here: at 16 bits the flat picture was read by the strange reader alone')

    def test_pillow_finds_the_layers(self):
        from PIL import Image
        for name, (_, _, _, typed) in pages.SIX.items():
            with self.subTest(name), Image.open(file(name, bits=8)) as im:
                groups = set(pages.GROUPS[name].values()) | {'</Layer group>'}
                got = [(n, box) for n, _, box, _ in im.layers if n not in groups]
                self.assertEqual([n for n, _ in got], ['the page itself', *(n for n, _ in typed)])
                for (n, box), (_, mm) in zip(got[1:], typed):
                    if mm:
                        x, y, w, high = shot(mm)
                        np.testing.assert_allclose(box, (x, y, x + w, y + high), atol=1.01, err_msg=n)

    def alone(self, got, name):
        """Which layers are not that pane drawn alone by main's drawer."""
        folder, wrong = main_has(name), []
        order = json.loads((folder / 'panes.json').read_text('utf-8'))
        there = {n: (place, dots) for n, _, place, dots in got['layers'] if n not in OWN}
        if sorted(there) != sorted(order):
            return ['the names']
        W, H = got['size']
        top = (1 << got['bits']) - 1
        for i, pane in enumerate(order):
            (x, y, w, high), dots = there[pane]
            whole = np.zeros((H, W, 4), dots.dtype)
            whole[y:y + high, x:x + w] = dots
            a = whole[..., 3:].astype(np.float64) / top
            for ground in (0, 1):
                want = np.load(folder / f'{i}-{ground}.npy')
                want = want if got['bits'] == 16 else eight(want)
                mine = np.round(ground * top * (1 - a) + whole[..., :3] * a)
                if np.abs(mine - want).max() > 1:
                    wrong.append(pane)
                    break
        return wrong

    def test_each_layer_is_its_pane_and_all_of_them_are_the_page(self):
        for name in pages.SIX:
            for bits, most in ((16, None), (8, 2)):
                with self.subTest(name, bits=bits):
                    got = strange(file(name, bits=bits))
                    self.assertEqual(got['bits'], bits)
                    self.assertAlmostEqual(got['dots'], 300, 2)
                    self.assertEqual(self.alone(got, name), [])
                    off = np.abs(np.round(laid(got)) - got['flat'].astype(float)).max(-1)
                    # The lowest layer is the colour of the page. So the pile begins on another colour, and the same comes out: layer 1 hides it.
                    np.testing.assert_array_equal(laid(got, .7), laid(got))
                    if bits == 8:
                        self.assertLessEqual(off.max(), most)
                    else:
                        partly = np.zeros(off.shape)
                        for _, _, (x, y, w, high), dots in got['layers']:
                            partly[y:y + high, x:x + w] += (dots[..., 3] > 0) & (dots[..., 3] < 65535)
                        self.assertTrue((off <= partly).all(), (off - partly).max())

    def test_pillow_gives_the_dots_of_each_layer(self):
        from PIL import Image
        for name in pages.SIX:
            with self.subTest(name), Image.open(file(name, bits=8)) as im:
                mine = {n: (place, dots) for n, _, place, dots in strange(file(name, bits=8))['layers']}
                for i, (n, _, box, _) in enumerate(list(im.layers)):
                    if n not in mine or not mine[n][1].size:
                        continue
                    (x, y, w, high), dots = mine[n]
                    self.assertEqual(tuple(box), (x, y, x + w, y + high))
                    # What the test does for Pillow. It lays a layer on the whole page, so its place is cut out. It takes a file to stand at the
                    # first layer already, so another is asked for before. And it takes the four planes for red, green, blue and cover, whatever
                    # number a file gives each: ours come as the cover, red, green and blue. And Pillow 12.2 counts where a layer's dots begin from the
                    # start of all layers, and reads from the start of the file: so it loads no layer of any file by itself.
                    with Image.open(file(name, bits=8)) as one:
                        one.seek(2 if i == 0 else 1)
                        one.seek(i + 1)
                        one.tile = [t._replace(offset=t.offset + one._layers_position) for t in one.tile]
                        a = np.array(one)[y:y + high, x:x + w][..., [1, 2, 3, 0]]
                    np.testing.assert_array_equal(a, dots, err_msg=n)

    def test_what_must_fail(self):
        name = 'plate'
        got = strange(file(name))
        flat = got['flat'].astype(float)
        self.assertTrue((np.abs(laid(got) - flat).max(-1) < 9).all())
        for i, (n, g, place, dots) in enumerate(got['layers']):
            some = got | {'layers': got['layers'][:i] + got['layers'][i + 1:]}
            gone = np.abs(laid(some) - flat).max(-1) > 9
            if n in OWN:
                on_grey = np.abs(laid(some, .7) - flat).max(-1) > 9                # black under black: begun on a grey, it is missed
                self.assertTrue(on_grey.any() if n == 'the page itself' else True, n)
                continue
            self.assertTrue(gone.any(), n)
            # Named from the dots: the one layer whose own cover holds every dot that is wrong, and that alone puts it right.
            hits = []
            for m, _, (x, y, w, high), a in got['layers']:
                cover = np.zeros(gone.shape, bool)
                cover[y:y + high, x:x + w] = a[..., 3] > 0
                if m not in OWN and (cover | ~gone).all():
                    order = [q for q in got['layers'] if q in some['layers'] or q[0] == m]
                    if (np.abs(laid(got | {'layers': order}) - flat).max(-1) < 9).all():
                        hits.append(m)
            self.assertEqual(hits, [n])
        pale = strange(file('pale'))
        self.assertGreater(np.abs(laid(pale | {'layers': pale['layers'][1:]}) - pale['flat']).max(), 9)
        moved = [(n, g, (p[0] + (n == 'title'), *p[1:]), a) for n, g, p, a in got['layers']]
        self.assertEqual(self.alone(got | {'layers': moved}, name), ['title'])
        W, H = got['size']
        full = np.dstack([got['flat'], np.full((H, W), 65535, np.uint16)])
        fake = [(n, g, p, a * 0) for n, g, p, a in got['layers'][:-1]] + [(got['layers'][-1][0], None, (0, 0, W, H), full)]
        np.testing.assert_array_equal(np.round(laid(got | {'layers': fake})), got['flat'])            # laid together it looks right
        self.assertEqual(len(self.alone(got | {'layers': fake}, name)), 7)

    def test_the_large_kind(self):
        for bits in (16, 8):
            a, b = strange(file('plate', 'psb', bits)), strange(file('plate', bits=bits))
            np.testing.assert_array_equal(a['flat'], b['flat'])
            self.assertEqual([q[:3] for q in a['layers']], [q[:3] for q in b['layers']])
            for q, r in zip(a['layers'], b['layers']):
                np.testing.assert_array_equal(q[3], r[3])

    @unittest.skipUnless(LIVE, 'NOT RUN: the pile of steps needs BENCH_PROGRAM and BENCH_HISTORY')
    def test_the_file_of_the_steps(self):
        with pile() as (S, _):
            c = quiet(lambda: bench.compose(S, 'steps', S.steps()))[0]
            for bits in (16, 8):
                f, said = quiet(c.write, Path(HOME.name) / f'steps-{bits}.psd', bits=bits)
                got = strange(f)
                np.testing.assert_array_equal(np.round(laid(got)), got['flat'])
                want = quiet(c.picture)[0]
                np.testing.assert_array_equal(got['flat'], want if bits == 16 else eight(want))
                self.assertEqual([n for n, *_ in got['layers']], ['the page itself', 'before the steps', 'deeper', 'calm skin', 'dim spot'])


@contextlib.contextmanager
def pile(name='one'):
    with tempfile.TemporaryDirectory(dir=HOME.name, ignore_cleanup_errors=True) as store, mock.patch.dict(os.environ, STREHL_EDIT_HISTORY='on'):
        with pages.at(store):
            S = quiet(pages.opened)[0]
            for do in pages.PILES[name]:
                quiet(do, S)
            yield quiet(pages.opened)[0], Path(store) / 'made-with-settings'


class Today(unittest.TestCase):
    """Line D: the pages as main draws them."""

    def test_the_six_pages_are_mains(self):
        own_store(self)
        for name in pages.SIX:
            with self.subTest(name):
                folder = main_has(name)
                c = quiet(pages.begun, name)[0]
                np.testing.assert_array_equal(quiet(c.picture)[0], np.load(folder / 'picture.npy'))
                for kind in ('png', 'svg', 'pdf'):
                    mine = quiet(c.write, Path(HOME.name) / 'today' / f'{name}.{kind}')[0].read_bytes()
                    self.assertEqual(mine == (folder / f'{name}.{kind}').read_bytes(), True, kind)
                other = main_has(name, '0.1')
                self.assertTrue((np.load(other / 'picture.npy') != np.load(folder / 'picture.npy')).any())
                for kind in ('png', 'svg', 'pdf'):
                    self.assertNotEqual((other / f'{name}.{kind}').read_bytes(), (folder / f'{name}.{kind}').read_bytes(), kind)


class Back(unittest.TestCase):
    """Line E."""

    def test_read_back(self):
        for name, (_, _, _, typed) in pages.SIX.items():
            for kind, bits in (('psd', 16), ('psd', 8), ('psb', 16), ('psb', 8)):
                with self.subTest(name, kind=kind, bits=bits):
                    p, _ = quiet(bench.panes, file(name, kind, bits))
                    got = strange(file(name, kind, bits))
                    self.assertEqual([q.name for q in p], ['the page itself', *(n for n, _ in typed)])
                    self.assertEqual([q.group for q in p][1:], [pages.GROUPS[name].get(n) for n, _ in typed])
                    for q, (n, g, place, dots) in zip(p, got['layers']):
                        self.assertEqual((q.name, q.group, q.place), (n, g, place))
                        np.testing.assert_array_equal(q.dots, dots)
                        np.testing.assert_allclose(q.box, [v / K for v in place], atol=.5 / K)
                    np.testing.assert_array_equal(p.flat(), got['flat'])
                    self.assertEqual(quiet(p.against, page(name))[0], [])
        p = quiet(bench.panes, file('plate'))[0]
        self.assertEqual([p[n].source for n in ('mirror', 'pit', 'species')], [['seen'], ['record: a list of parts'], ['open']])
        self.assertIn('record: a list of parts', repr(p))

    def test_a_file_of_another_program(self):
        got = strange(file('plate'))
        other = again(got, Path(HOME.name) / 'stranger.psd', xmp=b'')
        p, said = quiet(bench.panes, other)
        self.assertEqual([q.name for q in p], [n for n, *_ in got['layers']])
        self.assertIn('It has no table of the bench', repr(p))


# ---- a file saved again by somebody else ------------------------------------------------------------------------

def again(got, path, xmp=None, zipped=False, order=None):
    """Writes what `strange` read as another program would: its layers one by one, `zipped` or as bare bytes, with no line of the bench's writer.
    A layer is (name, folder, place, dots, hidden)."""
    W, H = got['size']
    kind = '>u2' if got['bits'] == 16 else '>u1'
    pad = lambda b, n: b + bytes(-len(b) % n)
    block = lambda key, b: b'8BIM' + key + struct.pack('>I', len(b)) + b
    records, data, folder = [], [], None

    def record(name, place, dots, section=0, hidden=False):
        x, y, w, high = place
        planes = [b'\0\0'] * 4
        if w and high:
            raw = [dots[..., c].astype(kind).tobytes() for c in (3, 0, 1, 2)]
            planes = [b'\0\2' + zlib.compress(p) for p in raw] if zipped else [b'\0\0' + p for p in raw]
        text = name.encode('utf-16-be')
        extra = pad(bytes([1]) + b'x', 4) + block(b'luni', pad(struct.pack('>I', len(text) // 2) + text, 4))
        extra += block(b'lsct', struct.pack('>I', section)) if section else b''
        records.append(struct.pack('>4iH', y, x, y + high, x + w, 4) + b''.join(struct.pack('>hI', c, len(p)) for c, p in zip((-1, 0, 1, 2), planes))
                       + b'8BIMnorm' + bytes((255, 0, 8 | 2 * hidden, 0)) + struct.pack('>III', len(extra) + 8, 0, 0) + extra)
        data.extend(planes)
    for name, group, place, dots, *hidden in got['layers']:
        if group != folder:
            if folder:
                record(folder, (0, 0, 0, 0), None, 1)
            if group:
                record('</Layer group>', (0, 0, 0, 0), None, 3)
            folder = group
        record(name, place, dots, 0, bool(hidden and hidden[0]))
    if folder:
        record(folder, (0, 0, 0, 0), None, 1)
    inside = struct.pack('>h', len(records)) + b''.join(records) + b''.join(data)
    inside = pad(inside, 4)
    if got['bits'] == 8:
        around = struct.pack('>I', len(inside)) + inside + struct.pack('>I', 0)
    else:
        around = struct.pack('>II', 0, 0) + block(b'Lr16', inside)
    xmp = got['xmp'] if xmp is None else xmp
    notes = [(1005, struct.pack('>IHHIHH', round(300 * 65536), 1, 1, round(300 * 65536), 1, 1))] + ([(1060, xmp)] if xmp else [])
    notes = b''.join(b'8BIM' + struct.pack('>H', n) + b'\0\0' + struct.pack('>I', len(b)) + pad(b, 2) for n, b in notes)
    Path(path).write_bytes(b'8BPS' + struct.pack('>H6xHIIHH', 1, 3, H, W, got['bits'], 3) + struct.pack('>I', 0) + struct.pack('>I', len(notes)) + notes
                           + struct.pack('>I', len(around)) + around + b'\0\0' + np.moveaxis(got['flat'], 2, 0).astype(kind).tobytes())
    return Path(path)


class Changed(unittest.TestCase):
    """Line F."""

    many = 0

    def held(self, layers, got, c=None, **how):
        Changed.many += 1
        f = again(got | {'layers': layers}, Path(HOME.name) / f'changed-{Changed.many}.psd', **how)
        return list(quiet(lambda: bench.panes(f).against(c or page('plate')))[0])

    def test_what_a_hand_did_in_the_file(self):
        for bits in (16, 8):
            got = strange(file('plate', bits=bits))
            rows = got['layers']
            with self.subTest(bits=bits):
                self.assertEqual(self.held(rows, got), [])
                for i, (n, g, (x, y, w, high), a) in enumerate(rows):
                    if n in OWN:
                        continue
                    put = lambda row: rows[:i] + [row] + rows[i + 1:]
                    painted = a.copy()
                    r, s = np.argwhere(a[..., 3] > 0)[0]
                    painted[r, s, 0] ^= 1
                    for layers, word in ((rows[:i] + rows[i + 1:], 'is not there'), (put(('other', g, (x, y, w, high), a)), "is called 'other'"),
                                         (put((n, g, (x + 3, y, w, high), a)), 'lies 3 dots to the right'), (put((n, g, (x, y, w, high), a, True)), 'is hidden'),
                                         (put((n, g, (x, y, w, high), painted)), 'has other dots')):
                        said = self.held(layers, got)
                        self.assertEqual(len(said), 1, (n, word, said))
                        self.assertTrue(said[0].startswith('In the file, ') and repr(n) in said[0] and word in said[0], said)
                    both = self.held(put(('other', g, (x + 3, y, w, high), a)), got)
                    self.assertEqual(sorted(both), sorted([f"In the file, {n!r} is not there", "In the file, 'other' is new"]))
                order = rows[:2] + [rows[3], rows[2]] + rows[4:]            # mirror and pit, in one folder
                self.assertEqual(self.held(order, got), ['In the file, the layers lie in another order'])

    def test_saved_again_without_a_change(self):
        got = strange(file('plate'))
        grown = []
        for n, g, (x, y, w, high), a in got['layers']:
            if n in OWN:
                grown.append((n, g, (x, y, w, high), a))
                continue
            b = np.pad(a, ((2, 3), (4, 1), (0, 0)))
            b[b[..., 3] == 0] = (9, 8, 7, 0)
            grown.append((n, g, (x - 4, y - 2, w + 5, high + 5), b))
        trimmed = []
        for n, g, (x, y, w, high), a in got['layers']:
            rows, columns = np.flatnonzero((a[..., 3] > 0).any(1)), np.flatnonzero((a[..., 3] > 0).any(0))
            r, s = slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1)
            trimmed.append((n, g, (x + s.start, y + r.start, s.stop - s.start, r.stop - r.start), a[r, s]))
        for layers in (grown, trimmed):
            for zipped in (False, True):
                for xmp in (None, b''):
                    self.assertEqual(self.held(layers, got, zipped=zipped, xmp=xmp), [], (zipped, xmp))

    def named(self, got, names, change=lambda n, row: row):
        """The file with its layers under other names, {old: new}, and its table as it was: (the layers read, what .against says)."""
        Changed.many += 1
        layers = [change(n, (names.get(n, n), g, place, a)) for n, g, place, a in got['layers']]
        p = quiet(bench.panes, again(got | {'layers': layers}, Path(HOME.name) / f'named-{Changed.many}.psd'))[0]
        return p, list(quiet(p.against, page('plate'))[0])

    def test_two_names_changed_over_and_the_table_left(self):
        """The case that the reader of line K's key found in the code: a source must not go to another layer's words."""
        told = {'beetle': [], 'mirror': ['seen'], 'pit': ['record: a list of parts'], 'species': ['open'], 'title': [], 'bar': [], 'sources': []}
        for bits in (16, 8):
            got = strange(file('plate', bits=bits))
            what = {q.name: q.what for q in quiet(bench.panes, file('plate', bits=bits))[0]}
            for a, b in itertools.combinations(told, 2):
                if bits == 16 and (a, b) != ('mirror', 'pit'):
                    continue
                with self.subTest(bits=bits, names=(a, b)):
                    p, said = self.named(got, {a: b, b: a})
                    self.assertEqual(said, [f'In the file, {a!r} is called {b!r}', f'In the file, {b!r} is called {a!r}'])
                    for now, was in ((a, b), (b, a)):
                        self.assertEqual((p[now].source, p[now].what), (told[was], what[was]))
                        self.assertIn(f'was called {was!r}', repr(p[now]))
                    for n in set(told) - {a, b}:
                        self.assertEqual((p[n].source, 'called' in repr(p[n])), (told[n], False))

    def test_a_source_goes_only_to_the_dots_that_it_was_said_of(self):
        got = strange(file('plate', bits=8))

        def painted(n, row):
            if n not in ('mirror', 'pit'):
                return row
            a = row[3].copy()
            r, s = np.argwhere(a[..., 3] > 0)[0]
            a[r, s, 0] ^= 1
            return (*row[:3], a)

        def moved(n, row):
            x, y, w, high = row[2]
            return row if n not in ('mirror', 'pit') else (row[0], row[1], (x + 3, y, w, high), row[3])
        over = {'mirror': 'pit', 'pit': 'mirror'}
        with self.subTest('changed over, and other dots'):              # the place still says it, and that is no proof
            p, _ = self.named(got, over, painted)
            for n in over:
                self.assertEqual((p[n].source, p[n].what), ([], ''))
                self.assertIn('nobody can say', repr(p[n]))
        with self.subTest('changed over, and moved'):
            p, _ = self.named(got, over, moved)
            for n in over:
                self.assertEqual((p[n].source, p[n].what), ([], ''))
                self.assertIn('nobody can say', repr(p[n]))
        with self.subTest('other dots alone'):
            p, _ = self.named(got, {}, painted)
            self.assertEqual(p['mirror'].source, ['seen'])
            self.assertIn('other dots than', repr(p['mirror']))
            self.assertNotIn('other dots than', repr(p['title']))
        with self.subTest('moved alone'):
            p, _ = self.named(got, {}, moved)
            self.assertEqual((p['mirror'].source, 'other dots' in repr(p['mirror'])), (['seen'], False))
        with self.subTest('a new name'):
            p, _ = self.named(got, {'mirror': 'wing'})
            self.assertEqual(p['wing'].source, ['seen'])
            self.assertIn("was called 'mirror'", repr(p['wing']))

    def test_the_table_has_the_words_that_a_layer_shows(self):
        rows = {r['name']: r for r in quiet(bench.panes, file('plate'))[0].table['layers']}
        self.assertEqual(len({tuple(sorted(r)) for r in rows.values()}), 1)                                     # rows of one shape
        self.assertEqual([rows[n]['text'] for n in ('the page itself', 'beetle', 'mirror', 'species')], [[], [], ['mirror'], ['species?']])
        self.assertIn('100 px', rows['bar']['text'])
        self.assertIn('pixels of the master', ' '.join(rows['bar']['text']))
        for words in ('no person has checked them', 'pit: a list of parts', 'open: species?'):
            self.assertIn(words, ' '.join(rows['sources']['text']))

    def planted(self, name, *blocks, ranges=b'', bits=16):
        """What `.against` says of the plate once an editor's blocks stand in the record of a layer or a folder: (the layers, the lines)."""
        Changed.many += 1
        real, words, f = psd._block, name.encode('utf-16-be'), Path(HOME.name) / f'planted-{Changed.many}.psd'

        def block(key, data):
            is_it = key == b'luni' and data[4:4 + 2 * struct.unpack('>I', data[:4])[0]] == words
            return real(key, data) + (b''.join(real(k, d) for k, d in blocks) if is_it else b'')

        def pack(form, *v):
            return struct.pack('>III', v[0] + len(ranges), 0, len(ranges)) + ranges if form == '>III' and ranges else struct.pack(form, *v)
        with mock.patch.object(psd, '_block', block), mock.patch.object(psd, 'struct', mock.Mock(wraps=struct, pack=pack)):
            quiet(page('plate').write, f, bits=bits)
        p = quiet(bench.panes, f)[0]
        return p, list(quiet(p.against, page('plate'))[0])

    def test_what_an_editor_does_beside_the_dots(self):
        """Each of these leaves name, place and dots as they were, and changes what is seen."""
        four, name = bytes(4), 'mirror'
        for key, data, word in ((b'iOpa', b'\x80\0\0\0', 'only 50 in 100'), (b'lmfx', four, 'effects'), (b'lfxs', four, 'effects'), (b'lfx2', four, 'effects'),
                                (b'vmsk', four * 2, 'mask'), (b'vsms', four * 2, 'mask'), (b'levl', four, 'light of what lies under it'),
                                (b'curv', four, 'light of what lies under it'), (b'hue2', four, 'light of what lies under it'),
                                (b'SoCo', four, 'filled'), (b'knko', b'\1\0\0\0', 'hole'), (b'brst', b'\0\0\0\1', 'colours'), (b'zzzz', four, "'zzzz'")):
            with self.subTest(key=key):
                p, said = self.planted(name, (key, data))
                self.assertEqual(len(said), 1, said)
                self.assertRegex(said[0], f"^In the file, '{name}': .*{word}")
                self.assertIn(word, repr(p[name]))
        with self.subTest('what an editor writes of itself changes nothing'):
            plain = (b'iOpa', b'\xff\0\0\0'), (b'knko', four), (b'brst', b''), (b'lyid', b'\0\0\0\7'), (b'clbl', b'\1\0\0\0'), (b'lclr', four * 2)
            self.assertEqual(self.planted(name, *plain, ranges=b'\0\0\xff\xff' * 10)[1], [])
        with self.subTest('it is mixed by brightness'):
            said = self.planted(name, ranges=b'\0\0\xff\xff' * 9 + b'\x20\x20\xff\xff')[1]
            self.assertTrue(said and all('brightness' in line for line in said), said)
        with self.subTest('a folder'):
            folder = page('plate') and next(q.group for q in quiet(bench.panes, file('plate'))[0] if q.group)
            p, said = self.planted(folder, (b'lmfx', four))
            inside = [q.name for q in p if q.group == folder]
            self.assertEqual(len(said), len(inside), said)
            self.assertTrue(all('effects' in line and repr(folder) in line for line in said), said)

    def test_the_flat_picture_alone_was_changed(self):
        for bits in (16, 8):
            for xmp in (None, b''):
                with self.subTest(bits=bits, table=xmp is None):
                    got = strange(file('plate', bits=bits))
                    flat = got['flat'].copy()
                    self.assertEqual(self.held(got['layers'], got | {'flat': flat}, xmp=xmp), [])
                    flat[7, 9, 1] ^= 1
                    said = self.held(got['layers'], got | {'flat': flat}, xmp=xmp)
                    self.assertEqual(len(said), 1, said)
                    self.assertRegex(said[0], '^(In the file|Against the page), the flat picture has other dots')

    def test_a_table_that_does_not_know_the_flat_picture_says_so(self):
        got = strange(file('plate'))
        xmp = re.sub(rb'"flat": "[0-9a-f]{64}"', b'"flat": null', got['xmp'])
        self.assertNotEqual(xmp, got['xmp'])
        self.assertRegex(' '.join(self.held(got['layers'], got, xmp=xmp)), 'nobody can say whether the flat picture')

    def test_the_number_of_a_layer_is_what_the_page_says(self):
        """`sha` and `place` by the words of the page of panes, from what the strange reader reads."""
        for name, bits in (('plate', 16), ('plate', 8), ('pale', 16)):
            rows = quiet(bench.panes, file(name, bits=bits))[0].table['layers']
            for r, (n, _, (x, y, _, _), a) in zip(rows, strange(file(name, bits=bits))['layers']):
                down, across = np.nonzero(a[..., 3])
                a = a[down.min():down.max() + 1, across.min():across.max() + 1].copy()
                a[a[..., 3] == 0] = 0
                h, w = a.shape[:2]
                self.assertEqual((r['name'], r['place']), (n, [int(x + across.min()), int(y + down.min()), w, h]))
                self.assertEqual(r['sha'], hashlib.sha256(f'{h} {w} {bits // 8}'.encode() + a.astype('<u2' if bits == 16 else 'u1').tobytes()).hexdigest())

    def test_whose_change_it_was(self):
        own_store(self)
        c = quiet(pages.begun, 'pale')[0]
        f = quiet(c.write, Path(HOME.name) / 'whose.psd')[0]
        got = strange(f)
        c.hand('long', text='other words', by='its person')
        said = list(quiet(lambda: bench.panes(f).against(c))[0])
        self.assertEqual(said, ["The page has changed since: 'long' has other dots"])
        moved = [(n, g, (p[0] + 3 * (n == 'beetle'), *p[1:]), a) for n, g, p, a in got['layers']]
        said = self.held(moved, got, c)
        self.assertEqual(said, ["In the file, 'beetle' lies 3 dots to the right from where it lay",
                                "The page has changed since: 'long' has other dots"])

    def test_a_broken_file_is_refused_in_words(self):
        for bits in (16, 8):
            whole = file(ANY, bits=bits).read_bytes()
            for i in range(40):
                f = Path(HOME.name) / f'cut-{bits}-{i}.psd'
                f.write_bytes(whole[:len(whole) * i // 40])
                with self.assertRaises(ValueError) as told:
                    quiet(lambda: [q.dots for q in bench.panes(f)] and bench.panes(f).flat())
                self.assertRegex(str(told.exception), r'[a-z]{3,} [a-z]{2,}')
                self.assertNotIsInstance(told.exception, UnicodeError)
                f.unlink()
        # A length that is wrong: each of the lengths up to the first layers in turn made larger and smaller.
        i = 26 + 4
        for at in (26, 30, 34 + struct.unpack('>I', whole[30:34])[0], 38 + struct.unpack('>I', whole[30:34])[0]):
            for by in (-3, 5, 2 ** 30):
                n = struct.unpack('>I', whole[at:at + 4])[0] + by
                if n < 0:
                    continue
                f = Path(HOME.name) / 'long.psd'
                f.write_bytes(whole[:at] + struct.pack('>I', n) + whole[at + 4:])
                with self.assertRaises(ValueError, msg=(at, by)):
                    quiet(lambda: [q.dots for q in bench.panes(f)] and bench.panes(f).flat())
        self.assertEqual(i, 30)


class Told(unittest.TestCase):
    """Line J."""

    def test_nothing_is_written_over(self):
        c = page(ANY)
        for kind in ('psd', 'psb'):
            f = Path(HOME.name) / f'there.{kind}'
            f.write_bytes(b'mine')
            with self.assertRaises(FileExistsError):
                quiet(c.write, f)
            self.assertEqual(f.read_bytes(), b'mine')
            quiet(c.write, f.with_name(f'there-2.{kind}'))
            late = Path(HOME.name) / f'late.{kind}'
            real = panes.psd.write

            def slow(*a, **k):
                late.write_bytes(b'came meanwhile')
                return real(*a, **k)
            with mock.patch.object(panes.psd, 'write', slow), self.assertRaises(FileExistsError):
                quiet(c.write, late)
            self.assertEqual(late.read_bytes(), b'came meanwhile')
            self.assertEqual(list(Path(HOME.name).glob(f'late.{kind}.*')), [])
        with self.assertRaises(ValueError):
            quiet(c.write, c.S.master.parent / 'beside.psd')
        self.assertFalse((c.S.master.parent / 'beside.psd').exists())

    def test_the_closed_places_are_not_taken(self):
        """A capture, and what is the desktop's own. The same name in a folder beside them is written."""
        c, home = page(ANY), Path(HOME.name) / 'closed'
        shots, own, free = home / 'shots', home / 'local' / 'strehl', home / 'free'
        for folder in (shots, own, free):
            folder.mkdir(parents=True)
        (shots / 'DSC00001.ARW').write_bytes(b'a shot')
        with mock.patch.dict(os.environ, LOCALAPPDATA=str(home / 'local')):
            for kind in ('psd', 'psb'):
                for folder in (shots, own):
                    with self.subTest(kind=kind, folder=folder.name), self.assertRaises(bench.closed.Closed):
                        quiet(c.write, folder / f'page.{kind}')
                quiet(c.write, free / f'page.{kind}')
        self.assertEqual([p.name for p in shots.iterdir()], ['DSC00001.ARW'])
        self.assertEqual(list(own.iterdir()), [])
        self.assertLessEqual({'page.psd', 'page.psb'}, {p.name for p in free.iterdir()})

    def test_a_writer_that_is_ended_leaves_only_a_part(self):
        out = Path(HOME.name) / 'ended'
        out.mkdir()
        run = subprocess.run([sys.executable, '-c', (
            "import os, sys, threading; sys.path[:0] = sys.argv[1:3]\nimport pages, pathlib\nout = pathlib.Path(sys.argv[3])\n"
            "def ends():\n    while not list(out.parent.glob('x.psd.*.part')): pass\n    os._exit(3)\n"
            "threading.Thread(target=ends, daemon=True).start()\npages.begun(sys.argv[4]).write(out)\n"), str(HERE), str(RECORD), str(out / 'x.psd'), ANY], capture_output=True)
        self.assertEqual(run.returncode, 3, run.stderr[-400:])
        self.assertTrue(list(out.iterdir()))
        self.assertTrue(all(p.name.endswith('.part') for p in out.iterdir()), list(out.iterdir()))

    def searched(self, f, words):
        """Which of the words stand in a file: as they are, in UTF-16 of both orders, and in every part once it is unpacked."""
        got = strange(f)
        hay = [f.read_bytes(), json.dumps([q[:2] for q in got['layers']]).encode()]
        for *_, dots in got['layers']:
            hay += [dots[..., c].astype(kind).tobytes() for c in range(4) for kind in (('>u1',) if got['bits'] == 8 else ('>u2', '<u2'))]
        return sorted({w for w in words for b in hay for form in ('utf-8', 'utf-16-le', 'utf-16-be')
                       if w.encode(form).lower() in b.lower() or json.dumps(w)[1:-1].encode(form).lower() in b.lower()})

    def test_the_file_tells_no_name_and_no_folder(self):
        from bench import small
        home = Path(HOME.name) / 'Odd Folder Ünd 77' / 'inner'
        home.mkdir(parents=True)
        master = home / 'Zq-verborgen-7.tiff'
        small.write(master, small.light())
        with mock.patch.dict(os.environ):
            S = quiet(bench.stack, str(master))[0]
            c = quiet(lambda: bench.compose(S, 'a page', page=(60, 40)))[0]
            quiet(c.pane, 'beetle', S, box=(5, 5, 20, 30))
            quiet(c.pane, 'word', 'a word', box=(30, 10))
            words = ['Zq-verborgen-7', 'Odd Folder Ünd 77', str(home), home.as_posix(), str(Path.home()), Path.home().as_posix(), os.environ['BENCH_STORE'],
                     str(Path(HOME.name))]
            for bits in (16, 8):
                f, said = quiet(c.write, Path(HOME.name) / f'telling-{bits}.psd', bits=bits)
                self.assertEqual(self.searched(f, words), [])
                self.assertIn('Read the names and the words before you send it', said)
            quiet(c.pane, str(home), 'a word', box=(30, 20))
            f, said = quiet(c.write, Path(HOME.name) / 'planted.psd')
            self.assertIn(str(home), self.searched(f, words))
            self.assertIn('inner', said)

    def test_no_folder_of_this_pc_goes_along(self):
        """In what the file says of a layer, also where a folder's name has a space."""
        own_store(self)
        there = r'C:\Odd Users\Zq Verborgen\my maps\x y.tif'
        c = quiet(pages.begun, 'pale')[0]
        quiet(c.pane, 'paper', 'a paper', box=(2, 2), source=f'record: {there}, page 3')
        words = ['Odd Users', 'Zq Verborgen', 'my maps', 'x y.tif']
        f = quiet(c.write, Path(HOME.name) / 'no-folder.psd')[0]
        self.assertEqual(self.searched(f, words), [])
        p = quiet(bench.panes, f)[0]
        self.assertEqual(p['paper'].source, ['record: a file of this PC, page 3'])
        with mock.patch.object(panes, '_no_path', lambda line: line):              # the search finds it where it is
            self.assertEqual(self.searched(quiet(c.write, Path(HOME.name) / 'a-folder.psd')[0], words), sorted(words))

    def test_what_is_owed_tells_no_folder(self):
        own_store(self)
        c = quiet(pages.begun, 'plate', 0, pages.GROUPS['plate'])[0]
        owed = h.Said(['drawn'], owed=[r'look at C:\Odd Users\my maps\x y.tif again'], unknown=[r'what \\server\my share\z.tif holds'])
        words = ['Odd Users', 'my maps', 'x y.tif', 'my share', 'z.tif']
        with mock.patch.object(h, 'marks_of', lambda what: owed):
            f = quiet(c.write, Path(HOME.name) / 'owed.psd')[0]
            self.assertEqual(self.searched(f, words), [])
            self.assertTrue(any(line.startswith('Owed: look at a file of this PC') for line in quiet(bench.panes, f)[0].table['said']))
            with mock.patch.object(panes, '_no_path', lambda line: line):          # the search finds them where they are
                self.assertEqual(self.searched(quiet(c.write, Path(HOME.name) / 'owed-told.psd')[0], words), sorted(words))

    def test_what_is_a_path(self):
        gone = 'a file of this PC'
        for line, want in ((r'C:\a b\c d\e f.tif', gone), (r"made with X=C:\a b\Bob's, old\e.tif, Y=2", f'made with X={gone}, Y=2'), ('D:/a b/c.tif', gone),
                           (r'"\\server\my share\x.tif" is one', f'"{gone}" is one'), ('/home/a b/c.txt', gone), ('see /home/me/c.txt', f'see {gone}'),
                           (r'%USERPROFILE%\My Pictures\a.tif', gone), (r'~\My Pictures\a.tif', gone), (r'photo b\x.tif', None), ('file:///C:/a%20b/c.tif', gone),
                           (r'C:\\a b\\c.tif', gone), (r'C:\only a folder', gone)):
            with self.subTest(line):
                got = panes._no_path(line)
                self.assertNotRegex(got, r'[\\]|a b|My P|share|home|only')
                if want:
                    self.assertEqual(got, want)
        for line in ('drawn/mixed', '3 of 4, 1/2 mm', 'by hand and/or by rule', 'light: a mix of two', "its person's word", 'https is no file'):
            self.assertEqual(panes._no_path(line), line)

    def test_what_is_off_is_not_in_it(self):
        own_store(self)
        c = quiet(pages.begun, 'plate', 0, pages.GROUPS['plate'])[0]
        quiet(c.pane, 'pit', None)
        f, said = quiet(c.write, Path(HOME.name) / 'off.psd')
        got = strange(f)
        self.assertNotIn('pit', [n for n, *_ in got['layers']])
        self.assertRegex(said, "not in the file, for it is off: 'pit'")

    def test_too_large_and_strange_names(self):
        S = quiet(bench.stack, 'made')[0]
        c = quiet(lambda: bench.compose(S, 'long', page=(30001 / K, 20 / K)))[0]
        quiet(c.pane, 'w', 'w', box=(1, .2), size=2)
        with mock.patch.object(panes.draw, 'layer', side_effect=AssertionError('a dot was drawn')), self.assertRaisesRegex(ValueError, r'\.psb'):
            quiet(c.write, Path(HOME.name) / 'too-long.psd')
        self.assertFalse((Path(HOME.name) / 'too-long.psd').exists())
        f = quiet(c.write, Path(HOME.name) / 'long.psb')[0]
        self.assertEqual(strange(f)['size'], (30001, 20))
        d = quiet(lambda: bench.compose(S, 'names', page=(40, 20)))[0]
        names = ['x' * 300, 'ä 蝶 a/b', ' ']
        for i, n in enumerate(names):
            quiet(d.pane, n, 'w', box=(2 + 9 * i, 5))
        for kind in ('psd', 'psb'):
            f = quiet(d.write, Path(HOME.name) / f'names.{kind}')[0]
            self.assertEqual([q.name for q in quiet(bench.panes, f)[0]][1:], names)
            self.assertEqual([n for n, *_ in strange(f)['layers']][1:], names)
        a = np.zeros((4, 4, 4), np.uint16)
        f = Path(HOME.name) / 'empty-name.psd'
        psd.write(f, a[..., :3], [psd.Layer('', lambda: (0, 0, a))], dots=K, icc=b'', xmp=b'', spare=io.BytesIO())
        self.assertEqual([q.name for q in quiet(bench.panes, f)[0]], [''])

    def test_two_gigabytes(self):
        class Full(io.BytesIO):
            def tell(self):
                return 2 ** 31 + super().tell()
        a = np.zeros((4, 4, 4), np.uint16)
        with self.assertRaisesRegex(ValueError, r'\.psb'):
            psd.write(Path(HOME.name) / 'two.psd', a[..., :3], [psd.Layer('a', lambda: (0, 0, a))], dots=K, icc=b'', xmp=b'', spare=Full())

    def test_a_light_that_lies_in_another_layer(self):
        f, said = quiet(page('masked').write, Path(HOME.name) / 'light.psd')
        told = "the light that 'dim' changes is baked into this layer, and moves with it"
        self.assertRegex(said, f"'beetle': .*{told}")
        p = quiet(bench.panes, f)[0]
        self.assertEqual(p['beetle'].note, told)
        self.assertEqual([q.name for q in p if q.note], ['beetle'])

    @unittest.skipUnless(LIVE, 'NOT RUN: the marks of steps need BENCH_PROGRAM and BENCH_HISTORY')
    def test_marks_and_what_does_not_undo(self):
        with pile() as (S, _):
            light = S.light[100:140, 100:140] * .5
            quiet(h.layer, S, light, at=(100, 100), marks=['drawn'], name='by hand')
            S = quiet(pages.opened)[0]
            c = quiet(lambda: bench.compose(S, 'marked', S.steps()))[0]
            f, said = quiet(c.write, Path(HOME.name) / 'marked.psd')
            p = quiet(bench.panes, f)[0]
            for text in (said, repr(p)):
                self.assertRegex(text, "'by hand'.*its light is drawn.*to take this layer out does not undo the step")
                self.assertRegex(text, 'Marks of the photograph: .*drawn')
                for owed in bench.history.marks_of(S).owed:
                    self.assertIn(owed[:40], text)
            real = panes._row
            with mock.patch.object(panes, '_row', lambda *a: real(*a) | {'note': ''}):                  # planted: written without it
                _, less = quiet(c.write, Path(HOME.name) / 'unmarked.psd')
            self.assertNotRegex(less, 'its light is drawn')


class Memory(unittest.TestCase):
    """A page takes at most the 40 bytes a dot that the page of compose promises, as test-bench-compose.py measures it: the private memory of a
    program of its own at its highest, read from outside, less what the same program holds before it draws."""

    BOUND = 40
    HEAD = ("import sys; sys.path.insert(0, sys.argv[1]); from bench import *; import numpy as np\n"
            "S = stack('made'); c = compose(S, sys.argv[2], page=(330, 330))\n")
    PLATE = ("c.pane('a', S, box=(1, 1, 215, 320)); c.pane('b', S, at=(300, 400), size=300, box=(220, 1, 100, 150))\n"
             "for i in range(10): c.pane(f'pointer {i}', 'a part', on='a', at=(300, 200 + 50 * i), source='seen')\n"
             "c.pane('title', 'A title of one line', box=(5, 5), size=48)\n")

    def peak(self, script, *given, env=None):
        import psutil
        import time
        run = subprocess.Popen([sys.executable, '-c', script, str(HERE), *map(str, given)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        its, most = psutil.Process(run.pid), 0
        while run.poll() is None:
            with contextlib.suppress(psutil.Error):
                # In an environment of its own python.exe only starts the real Python: that one draws.
                all_ = [p.memory_info() for p in (its, *its.children(recursive=True)) if p.name().lower().startswith('python')]
                most = max(most, sum(getattr(m, 'peak_pagefile', m.rss) for m in all_))
            time.sleep(.01)
        out, wrong = run.communicate()
        self.assertEqual(wrong[-600:], b'')
        return most, out.decode()

    def a_dot(self, view, kind, name):
        out = Path(HOME.name) / f'{name}.{kind}'
        before, _ = self.peak(self.HEAD + self.PLATE, name + ' before')
        after, dots = self.peak(self.HEAD + self.PLATE + view + "import contextlib, io\nwith contextlib.redirect_stdout(io.StringIO()): c.write(sys.argv[3])\n"
                                "d = c._drawn()[0]; print(round(d.size[0] * c.dpi / 25.4) * round(d.size[1] * c.dpi / 25.4))\n", name, out)
        self.assertTrue(out.is_file())
        got = (after - before) / int(dots.split()[-1])
        print(f'{name}: {got:.1f} bytes a dot, of {int(dots.split()[-1]):,} dots')
        self.assertGreater(got, 6)                  # it was drawn, and it was measured
        return got

    @needs_engine
    def test_a_layered_file(self):
        self.assertLess(self.a_dot('', 'psd', 'layered'), self.BOUND)

    @needs_engine
    def test_pulled_apart(self):
        self.assertLess(self.a_dot('c.apart = .1\n', 'png', 'straight'), self.BOUND)
        self.assertLess(self.a_dot('c.apart, c.turn, c.tilt = .1, 40, 10\n', 'png', 'turned'), self.BOUND)
        self.assertLess(self.a_dot('c.apart, c.turn, c.tilt = .1, 40, 10\n', 'psd', 'turned and layered'), self.BOUND)

    @unittest.skipUnless(LIVE, 'NOT RUN: the pictures of steps need BENCH_PROGRAM and BENCH_HISTORY')
    def test_the_pictures_of_the_steps_are_not_held_together(self):
        """Nine steps take no whole picture a step more than three. The pictures are developed before, by a run that is not measured."""
        high = {}
        for many in (3, 9):
            with tempfile.TemporaryDirectory(dir=HOME.name, ignore_cleanup_errors=True) as store, mock.patch.dict(os.environ, STREHL_EDIT_HISTORY='on'):
                with pages.at(store):
                    S = quiet(pages.opened)[0]
                    for i in range(many):
                        quiet(h.record, S, {'exposure': -.05 * (i + 1)}, name=f'deeper {i + 1}')
                    script = ("import sys; sys.path.insert(0, sys.argv[1]); from bench import *\nS = stack('made with settings', author='night agent')\n"
                              "c = compose(S, 'steps', S.steps()); a = c.picture(); print(a.size * a.itemsize)\n")
                    self.peak(script)
                    high[many], said = self.peak(script)
        whole = int(said.split()[-1])
        print(f'three steps {high[3] / 1e6:.0f} MB, nine {high[9] / 1e6:.0f} MB, a whole picture {whole / 1e6:.1f} MB')
        self.assertLess(high[9] - high[3], 6 * whole)

    @unittest.skipUnless(LIVE, 'NOT RUN: the pictures of steps need BENCH_PROGRAM and BENCH_HISTORY')
    def test_no_room_for_the_pictures(self):
        with pile() as (S, _):
            with mock.patch('shutil.disk_usage', lambda p: mock.Mock(free=1000)), self.assertRaisesRegex(MemoryError, '3 pictures of the steps .* on disk'):    # to make the third step developed one
                quiet(lambda: bench.compose(S, 'no room', S.steps()).picture())


if __name__ == '__main__':
    unittest.main()
