"""The green scarab's final made again from its kept files, first unchanged and then without crumb 5. No fold, no render, no engine. For this photograph only.

    python -B open-scarab.py SCRATCH merge     once, before: the merge under the final, whose file is gone, made again by the program that made it
    python -B open-scarab.py SCRATCH
    python -B open-scarab.py SCRATCH look 2|4   W, for the tries: the merge's light in A outside E, before the look; E is K grown by 2 or by 4 px. Not before the lines have the reader's word

It runs `lay` of qf-mends2/scarab-discs.py, the program that made the final, as it stands there. Only its folders are others, so that it writes into SCRATCH and nowhere else, and it is stopped from writing its own result.
Line 0 first: the unchanged run against the kept array and against the TIFF. If a px differs, it ends there. Then once more with the merge's own light in crumb 5, which `lay` of the bench cannot do: it frees all fills or none.
Then the two sharp shots of each place through the same finish, laid by `through` with nothing held: at the crumb the planes 66 and 65 that the lane qf-colourplanes took, elsewhere those that its count names sharpest, smoothed over 5 cells of 16 px.
Written: control.npy, open.npy, the picture of the last row; hole.npy, the px whose light the finish had filled; place.npz, what the checks read; told.json."""
import json
import pathlib
import sys
import types

import numpy as np

HERE, TO = pathlib.Path(__file__).resolve().parent, pathlib.Path(sys.argv[1]).resolve()
OLD = HERE.parents[2] / 'quality-fixes-2026-12-18'
FINAL = pathlib.Path('G:/strehl-work/finals-2026-12-28-revised/green-scarab-a2-no-grid-mended-r2.tif')
CRUMB, BOX = (1911, 2030), (1911 - 600, 2030 - 181 - 600, 1200, 1200)         # of the upright merge; of the finished picture
COUNT = pathlib.Path('G:/strehl-work/qf-colourplanes/count/scarab-2.npz')
TO.mkdir(parents=True, exist_ok=True)
for name in ('store', 'local', 'roaming', 'tmp'):
    (TO / name).mkdir(exist_ok=True)

text = (OLD / 'qf-mends/setup.py').read_text('utf-8')                           # its folders, and no program: nothing here may start the engine
for a, b in (("BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'store')", f"BENCH_STORE={str(TO / 'store')!r}, BENCH_HOME={str(TO / 'store')!r}"),
             ("LOCALAPPDATA=str(G / 'local'), APPDATA=str(G / 'roaming')", f"LOCALAPPDATA={str(TO / 'local')!r}, APPDATA={str(TO / 'roaming')!r}"),
             ("TEMP=str(G / 'tmp'), TMP=str(G / 'tmp')", f"TEMP={str(TO / 'tmp')!r}, TMP={str(TO / 'tmp')!r}"),
             ("BENCH_PROGRAM=f'{BIN}/strehl-main-f09ec43b3.exe', BENCH_HISTORY=f'{BIN}/strehl-history-main-f09ec43b3.exe', ", ''), ("BENCH_LANE='qf-mends'", "BENCH_LANE='tb-retouch2'"),
             ('memguard.limit(2.5)', "memguard.limit(float(__import__('os').environ['GUARD_GB']))"), ('OUT.mkdir(exist_ok=True)\n', '')):
    assert text.count(a) == 1, a
    text = text.replace(a, b)
setup = types.ModuleType('setup')
setup.__file__ = str(OLD / 'qf-mends/setup.py')
sys.modules['setup'] = setup
exec(compile(text, setup.__file__, 'exec'), setup.__dict__)

word, sys.argv = sys.argv[2:], ['scarab-discs.py', 'both-5']
discs = types.ModuleType('discs')
discs.__file__ = str(OLD / 'qf-mends2/scarab-discs.py')
exec(compile((OLD / 'qf-mends2/scarab-discs.py').read_text('utf-8'), discs.__file__, 'exec'), discs.__dict__)
discs.NOGRID = TO / 'nogrid-5'
if word == ['merge']:
    discs.merge()
    sys.exit()
sys.path.insert(0, str(OLD / 'qf-mends'))
import both                                                                     # noqa: E402
import choose                                                                   # noqa: E402

import both                                                                     # noqa: E402
import choose                                                                   # noqa: E402
import opening                                                                  # noqa: E402

opening.kept_run(both.G / 'store', TO / 'store')
f = sys.modules['bench.remake'].Finish('green-scarab-a2')
assert any((TO / 'store/through').glob(f'{f.name}-*-{f.text[:8]}*')), 'the kept run is of other rows: all rows would run anew'
kept, hold, nogrid = {}, {k: list(v) for k, v in choose.HOLD.items()}, both.NOGRID
t = both.newer()
print(t, flush=True)


def laid(picture):
    """What `lay` makes, kept here instead of written there."""
    choose.HOLD.update({k: list(v) for k, v in hold.items()})
    both.NOGRID, both.newer, save = nogrid, lambda: picture, np.save
    np.save = lambda file, a: kept.__setitem__('new', a)
    try:
        discs.lay()
    finally:
        np.save = save
    return kept.pop('new')


merge = np.rot90(both.tifffile.memmap(both.MIX / 'master.tiff', mode='r'), 1)
# `lay` proves its way against the older picture first. Near the crumb that picture is given what the opened run gives, or the proof could not hold; every px elsewhere is still proved.
first, load, (x, y) = {}, np.load, (CRUMB[0], CRUMB[1] - 181)


class Lazy:
    def __init__(self, a):
        self.a = a

    def __getitem__(self, s):
        out, i = np.array(self.a[s]), np.arange(len(self.a))[s]
        near = np.abs(i - y) < 200
        out[near, x - 200:x + 200] = first['codes'][i[near], x - 200:x + 200]
        return out


def laid_over(opened):
    """What `lay` makes over another kept light."""
    first.clear()

    def run(parts, **more):
        codes, k = opened.run(parts, **more)
        first.setdefault('codes', codes)
        return codes, k
    both.np.load = lambda name, *a, **k: Lazy(load(name, *a, **k)) if str(name).endswith('finished-both-3.npy') else load(name, *a, **k)
    try:
        return laid(types.SimpleNamespace(run=run))
    finally:
        both.np.load = load


if word[:1] == ['look']:
    opening.look(laid_over, 'scarab', t, merge, (BOX[0], BOX[1] + 181), TO, int(word[1]))
    sys.exit()
control = laid(t)
np.save(TO / 'control.npy', control)
told = {'line 0': opening.line_0(control, {'array': np.load(both.OUT / 'finished-both-5.npy', mmap_mode='r'), 'tiff': both.of_the_file(FINAL, control.shape)}, TO)}
opened, whole = opening.opened(t, merge, CRUMB, TO / 'opened')
new = laid_over(opened)
np.save(TO / 'open.npy', new)
H = whole[181:181 + len(new)]                                                   # in the frame of the finished picture
np.save(TO / 'hole.npy', H)
told['F'] = opening.place_and_reach(new, control, H, 3)
(TO / 'told.json').write_text(json.dumps(told, indent=1), 'utf-8')

w = both.window(both.STORE / both.WINDOWS['two']).wide
(x0, y0), (high, wide) = w.where(0, 0), w.shape
with np.load(COUNT) as z:
    sharp = both.cv2.medianBlur(z['sharp'][..., 1].astype(np.uint16), 5).astype(int)
with np.load(COUNT.with_suffix('.drawing.npz')) as z:
    pair = both.cv2.medianBlur(z['t'][..., 1].argmax(0).astype(np.uint16), 5).astype(int)
other = np.where(pair >= sharp, sharp + 1, sharp - 1).clip(0, len(w.numbers) - 1)
i, j = np.indices(sharp.shape)
here = np.hypot(16 * j + 8 + x0 - CRUMB[0], 16 * i + 8 + y0 - CRUMB[1]) < 112
shots = {}
for name, cells, plane in (('one', sharp, 66), ('two', other, 65)):
    cells = np.where(here, plane, cells)
    near = np.hypot(16 * j + 8 + x0 - CRUMB[0], 16 * i + 8 + y0 - CRUMB[1]) < 1000
    light, each = np.array(w.whole, np.float32), np.kron(np.where(near, cells, -1), np.ones((16, 16), int))
    for k in np.unique(cells[near]):
        a, b = np.nonzero(each == k)
        light[a, b] = np.asarray(w.planes[k], np.float32)[a, b]
    shots[name] = t.lay((w, light), bare=True, freed=True).codes
    print('shot', name, 'planes', np.unique(cells[near]).tolist(), flush=True)
held, own = np.load(t._folder / 'held.npy', mmap_mode='r'), t.codes
opening.place(TO / 'place.npz', BOX, final=control, open=new, hole=H, busy=np.asarray(held[181:181 + len(new)]) | opening.differs(control, own), **shots)
