"""The green scarab's finished file made again from its kept steps, any of them left out. No fold, no render, no engine. For this photograph only.

It takes the programs that made the file as they stand (qf-mends, qf-mends2/scarab-discs.py) and gives them other folders, so that nothing is written but in
this lane's scratch. `lay` of scarab-discs.py proves itself against an older finished picture and is one piece, so its steps stand here once more, each by itself.

    python -B walk.py merge      once, before all else: the merge without the grid under the final, whose file is gone, made again

As a module: t, the kept run of the finish; grid(), mends(leave), discs(picture); made(parts), the last row over them."""
import os
import pathlib
import shutil
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
OLD, TO = HERE.parent, pathlib.Path('G:/strehl-work/qf-n7') / os.environ.get('WALK', 'walk')     # another folder leaves the store of line 0 empty
FINAL = pathlib.Path('G:/strehl-work/finals-2026-12-28-revised/green-scarab-a2-no-grid-mended-r2.tif')
if os.environ.get('BENCH_LANE') != 'qf-n7':
    sys.exit('start it by the launcher of the lane')
for name in ('store', 'local', 'roaming', 'tmp'):
    (TO / name).mkdir(parents=True, exist_ok=True)

text = (OLD / 'qf-mends/setup.py').read_text('utf-8')                           # its folders, and no program of the engine
for a, b in (("BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'store')", f"BENCH_STORE={str(TO / 'store')!r}, BENCH_HOME={str(TO / 'store')!r}"),
             ("LOCALAPPDATA=str(G / 'local'), APPDATA=str(G / 'roaming')", f"LOCALAPPDATA={str(TO / 'local')!r}, APPDATA={str(TO / 'roaming')!r}"),
             ("TEMP=str(G / 'tmp'), TMP=str(G / 'tmp')", f"TEMP={str(TO / 'tmp')!r}, TMP={str(TO / 'tmp')!r}"),
             ("BENCH_PROGRAM=f'{BIN}/strehl-main-f09ec43b3.exe', BENCH_HISTORY=f'{BIN}/strehl-history-main-f09ec43b3.exe', ", ''), ("BENCH_LANE='qf-mends'", "BENCH_LANE='qf-n7'"),
             ('memguard.limit(2.5)', "memguard.limit(float(os.environ.get('GUARD_GB', '2.5')))"), ('import memguard', 'import os, memguard'), ('OUT.mkdir(exist_ok=True)\n', '')):
    if text.count(a) != 1:
        sys.exit(f'setup.py is another: {a}')
    text = text.replace(a, b)
setup = types.ModuleType('setup')
setup.__file__ = str(OLD / 'qf-mends/setup.py')
sys.modules['setup'] = setup
exec(compile(text, setup.__file__, 'exec'), setup.__dict__)

word, sys.argv = sys.argv[1:], ['scarab-discs.py', 'both-5']
six = types.ModuleType('six_discs')
six.__file__ = str(OLD / 'qf-mends2/scarab-discs.py')
exec(compile((OLD / 'qf-mends2/scarab-discs.py').read_text('utf-8'), six.__file__, 'exec'), six.__dict__)
six.NOGRID = pathlib.Path('G:/strehl-work/qf-n7/walk/nogrid-5')
sys.argv = [sys.argv[0], *word]
if __name__ == '__main__' and word == ['merge']:
    if six.NOGRID.exists():
        sys.exit('it is there already')
    six.merge()
    sys.exit()

sys.path.insert(0, str(OLD / 'qf-mends'))
import both                                                                     # noqa: E402
import choose                                                                   # noqa: E402
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402

LANE = both.G / 'store/through'                                                 # what the rows before the last gave, kept by the lane that made the file
RUN = [f for one in LANE.iterdir() for f in one.iterdir()]
f = sys.modules['bench.remake'].Finish('green-scarab-a2')
FRESH = not (TO / 'store/through').exists()                                     # nothing that a run before this one had made
for one in LANE.iterdir():
    there = TO / 'store/through' / one.name
    if f.text[:8] not in one.name:
        sys.exit('the kept run is of other rows of the finish: all of them would run anew')
    if not there.is_dir():
        there.mkdir(parents=True)
        for q in one.iterdir():
            shutil.copyfile(q, there / q.name)
        shutil.copyfile(there / 'drawn.npy', there / 'held.npy')                # which px the finish holds, under its older name
if [p.name for p in (TO / 'store/through').glob('*/laid-*')]:
    sys.exit('the store holds pictures that were laid before')
t = both.newer()
gone = lambda q: tuple(q[:2]) in six.OUT_
for v in choose.HOLD.values():
    v[:] = [q for q in v if not gone(q)]
both.NOGRID = six.NOGRID
grid = lambda: list(both.cells_of_it())                                         # the px of the merge without the grid


def mends(leave=()):
    """The mends of the three windows, less those in `leave`: (window's name, the number of the mend in its list)."""
    parts = []
    for name in both.WINDOWS:
        z = np.load(both.OUT / f'light-{name}.npz')
        _, m, who, _ = both.state(name)
        for window, n in leave:
            m = np.where(who == n, 0, m) if window == name else m
        parts.append((int(z['at'][1]), int(z['at'][0]), z['light'], m.astype(np.float32)))
    return parts


def discs(new, some=lambda q: True):
    """The older final's px laid back in the finished picture, with a rim of 4 px, as scarab-discs.py does it."""
    for q in choose.AGAIN + choose.TOOTH:
        if gone(q) or not some(q):
            continue
        x, y, r = q[:3]
        n = r + six.FADE
        c = np.s_[y + both.Y - n:y + both.Y + n + 1, x - n:x + n + 1]
        i, j = np.ogrid[c]
        w = np.clip((r + six.FADE - np.hypot(i - y - both.Y, j - x)) / six.FADE, 0, 1)[..., None]
        w = w * w * (3 - 2 * w)
        new[c] = np.where(w > 0, np.rint(t.codes[c] * w + new[c] * (1 - w)), new[c]).astype(np.uint16)
    return new


def made(parts):
    return np.array(t.run(parts)[0])


def differ(a, b):
    out = np.zeros(a.shape[:2], bool)
    for i in range(0, len(a), 512):
        out[i:i + 512] = (np.asarray(a[i:i + 512]) != b[i:i + 512]).any(-1)
    return out


def before(c, parts=()):
    """The light that the last row reads, in the square c of the upright merge, with these parts in it by the rule of `Through.run`: float32, all three colours."""
    up, own = (np.load(t._folder / n, mmap_mode='r') for n in (t._told['light'], 'held.npy'))
    out, hold = np.array(up[c], np.float32), np.asarray(own[c])
    a, b = c[0].start, c[1].start
    for i, j, v, m in parts:
        i0, i1, j0, j1 = max(i, a), min(i + m.shape[0], a + out.shape[0]), max(j, b), min(j + m.shape[1], b + out.shape[1])
        if i0 >= i1 or j0 >= j1:
            continue
        to, of = np.s_[i0 - a:i1 - a, j0 - b:j1 - b], np.s_[i0 - i:i1 - i, j0 - j:j1 - j]
        q, was = np.where(hold[to], 0, np.minimum(m[of], 1))[..., None], out[to]
        out[to] = np.where(q > 0, np.where(q >= 1, v[of], was + q * (v[of] - was)), was)
    return out
