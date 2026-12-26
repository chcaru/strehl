"""Shared by this lane: the kept windows (read only), a small piece of one for the numpy merge, the measure, the lock.

Every array is upright, [row, column, red green blue], in sensor steps (DN) above black. A place is x, y of the full-size
upright picture. The kept windows were filled by an older build, so every fold here is a look, never that build's proof."""
import contextlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time

for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):                          # else every Python process reserves about 1.5 GB
    os.environ.setdefault(_v, '4')
import numpy as np                                                              # noqa: E402
import psutil

HERE = pathlib.Path(__file__).resolve()
G = pathlib.Path('G:/strehl-work/qf-lostdrawing')
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')                       # read only
os.environ.setdefault('BENCH_PROGRAM', 'G:/strehl-work/tb3-window/bin/strehl-f8.exe')
os.environ.update(BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'home'), BENCH_LANE='qf-lostdrawing',
                  BENCH_LOCKS='C:/strehl-scratch/impl/locks', LOCALAPPDATA=str(G / 'local'), TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'))
os.environ.update({'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'})
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
import bench                                                                    # noqa: E402
from bench import pace, render, replay as _                                           # noqa: E402,F401
from bench.detail import blur                                                   # noqa: E402
R = sys.modules['bench.replay']                                                 # the module: bench.replay is the call
R.THREADS = 3
PROGRAM = pathlib.Path(os.environ['BENCH_PROGRAM'])

WING = 2960, 3570
SUBJECTS = 'dragonfly', 'beetle', 'scarab'
NOISE2, SLOPE = 1.7795560359954834, .40400001406669617                          # the injected model: variance of one photosite
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
ARMS = {'today': {}, 'haze': HAZE, 'haze from 1': HAZE | {'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1'},
        'pits': HAZE | {'STREHL_PYRAMID_PITS': 'two-reads'}, 'one exposure': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'},
        'pits from 1': HAZE | {'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1', 'STREHL_PYRAMID_PITS': 'two-reads'}, 'per level': {'STREHL_HULL': 'per-level', 'STREHL_SITE_LIFT': 'off'}, 'no lift': {'STREHL_SITE_LIFT': 'off'}}


def _watch(most_gb):
    """Ends this program over `most_gb` of its own memory, and what it started under 10 GB of free memory."""
    me = psutil.Process()

    def look():
        while True:
            if me.memory_info().private > most_gb * 2 ** 30:
                print('guard: over %g GB, ended' % most_gb, flush=True)
                for m in mine:
                    pace.drop(*m)
                os._exit(9)
            if psutil.virtual_memory().available < 10 * 2 ** 30:
                for child in me.children(recursive=True):
                    with contextlib.suppress(psutil.Error):
                        if '_watch' in child.cmdline():                         # the bench's own helper: it gives the lock back if I die
                            continue
                        print('guard: under 10 GB free, my child ended', flush=True)
                        child.kill()
            with contextlib.suppress(psutil.Error):
                if sum(c.memory_info().private for c in me.children(recursive=True)) > 8 * 2 ** 30:
                    print('guard: my child over 8 GB, ended', flush=True)
                    [c.kill() for c in me.children(recursive=True) if '_watch' not in c.cmdline()]
            time.sleep(.3)
    threading.Thread(target=look, daemon=True).start()


mine = []
_watch(6.5)


def room():
    """GB that may still be promised and GB free, by the root's own script."""
    t = subprocess.run(['pwsh', '-NoProfile', '-File', 'C:/strehl-scratch/impl/root/mem.ps1'], capture_output=True, text=True, timeout=60).stdout
    return tuple(float(v) for v in re.findall(r'_gb=([\d.]+)', t)[:2]) or (0., 0.)


@contextlib.contextmanager
def held(what, need=14):
    """The root's rule of this night: one queue, three slots, gpu.lock to gpu3.lock. One of the three oldest tickets takes whichever
    folder it can make, with `need` GB of room and free. Not for a job over 8 GB. Both are given back on every way out that Python sees."""
    root = render.locks()
    queue, ticket, got, slot, me = root / 'queue', None, None, None, threading.get_ident()
    try:
        while True:
            if ticket is None or not ticket.exists():
                ticket = pace.take(queue, 'qf-lostdrawing', what)
            if ticket.name in pace.turns(queue)[:3] and not (root / 'quiet.flag').exists() and min(room()) >= need:
                for name in ('gpu.lock', 'gpu2.lock', 'gpu3.lock'):
                    ready = root / ('.qf-lostdrawing-%d-%d' % (os.getpid(), me))
                    ready.mkdir(exist_ok=True)
                    text = 'qf-lostdrawing %s pid %d %s\n%s\nthread %d\n' % (what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S'), pace.born(), me)
                    (ready / 'owner.txt').write_text(text, 'utf-8')
                    try:
                        ready.rename(root / name)
                        got, slot = text, root / name
                        break
                    except OSError:
                        shutil.rmtree(ready, ignore_errors=True)
                if got:
                    break
            time.sleep(3)
        print(time.strftime('%H:%M:%S'), what, 'has', slot.name, flush=True)
        mine.append((ticket, slot, got))
        pace._mine.append(me)
        yield
    finally:
        if me in pace._mine:
            pace._mine.remove(me)
        mine.clear()
        pace.drop(ticket, slot or root / 'none', got)


def opened(name):
    """A kept window with my own store beside it: nothing is written where it lies."""
    return bench.Window(KEPT / name, PROGRAM, G / 'store', 1)


def corner(w):
    """x, y of the first pixel of all that was kept, and its width and height."""
    x, y, a, b = bench._upright(w._rect, w._size, w.turn)
    return x, y, a, b


class Piece(bench.Window):
    """A small rectangle of a kept window, and some of its planes only, for the numpy merge: `Merge` of bench/replay.py runs on
    it unchanged. `half` px round x, y; grown so that the pyramid's grid keeps its phase to the coarsest size."""

    def __init__(self, w, x, y, half, planes=None):
        super().__init__(w.folder, w.program, w.store, w.turn)
        X, Y, gw, gh = self.about['rect']
        step = 1 << len(self.about['thresholds'])
        lx, ly = self._size[0] - 1 - y, x                                         # upright to lying, one quarter turn
        lo = [max((v // 2 - half // 2 - r) // step * step, 0) for v, r in ((lx, X), (ly, Y))]
        hi = [min(-(-(v // 2 + half // 2 - r) // step) * step, n) for v, r, n in ((lx, X, gw), (ly, Y, gh))]
        self._cut = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        self._whole_grid = gh, gw
        self.about = dict(self.about, rect=[X + lo[0], Y + lo[1], hi[0] - lo[0], hi[1] - lo[1]])
        if planes is not None:
            self.frames = [f for f in self.frames if f['plane'] in planes]
            self.numbers = [f['plane'] for f in self.frames]
        self._rect = [2 * v for v in self.about['rect']]
        self._place = self._rect
        self._full = bench.Window(w.folder, w.program, w.store, w.turn)          # all of it, with the same planes in the same order
        self._full.frames = self.frames
        self._full.numbers = self.numbers
        self._cache, self._keep = {}, False

    @property
    def wide(self):
        return self

    def _read(self, k):
        if k not in self._cache:
            data = self._full._read(k)[(..., *self._cut)].copy()
            if not self._keep:
                return data
            self._cache[k] = data
        return self._cache[k]

    def load(self):
        self._keep = True
        for k in range(len(self.frames)):
            self._read(k)
        return self

    @property
    def whole(self):
        flat = np.memmap(self.folder / 'whole.f32', '<f4', 'r').reshape(-1, *self._whole_grid)
        return self._stand(bench._picture(self, np.array(flat[(..., *self._cut)])))


def cut(w, a, x, y, half):
    """`half` px round x, y out of an upright array that begins at w.where(0, 0)."""
    x0, y0 = w.where(0, 0)
    return np.ascontiguousarray(a[y - y0 - half:y - y0 + half, x - x0 - half:x - x0 + half])


# ---- the measure: the reviewer's (wiped.py) ----------------------------------------------------------------------------

def band(g):
    """Green, detail of 1 to 4 px."""
    return blur(g, 1.) - blur(g, 4.)


_white = np.random.default_rng(1).standard_normal((512, 512))
WHITE = band(_white)[50:-50, 50:-50].std()                                      # what the band leaves of white noise


def fine(b):
    """Fine structure: the robust scale of a band, DN."""
    return 1.48 * np.median(np.abs(b))


def noise(light):
    """The model's noise in that band at this light, DN. Every px as if of its own photosite, as the reviewer reckons."""
    return WHITE * np.sqrt(NOISE2 + SLOPE * max(float(light), 0))


def held_of(b, ref):
    """How much of `ref`'s own pattern `b` holds (slope), and how alike the two are."""
    b, ref = b - b.mean(), ref - ref.mean()
    return float((b * ref).sum() / (ref ** 2).sum()), float((b * ref).sum() / np.sqrt((b ** 2).sum() * (ref ** 2).sum()))


def measured(w, a, x, y, ref, side=32):
    """Fine structure of green at a square, its share of the sharp plane's, the slope on that plane and the likeness."""
    h = side // 2
    b, r = (band(cut(w, v, x, y, h + 20)[..., 1].astype(np.float64))[20:-20, 20:-20] for v in (a, ref))
    return fine(b), fine(b) / fine(r), *held_of(b, r)
