"""The green scarab's final made again from its kept files, first unchanged and then without crumb 5. No fold, no render, no engine. For this photograph only.

    python -B open-scarab.py SCRATCH

It runs `lay` of qf-mends2/scarab-discs.py, the program that made the final, as it stands there. Only its folders are others, so that it writes into SCRATCH and nowhere else, and it is stopped from writing its own result.
Line 0 first: the unchanged run against the kept array and against the TIFF. If a px differs, it ends there. Then once more with the merge's own light in crumb 5, which `lay` of the bench cannot do: it frees all fills or none.
Written: control.npy, open.npy, the picture of the last row; hole.npy, the px whose light the finish had filled; told.json."""
import json
import pathlib
import sys
import types

import numpy as np

HERE, TO = pathlib.Path(__file__).resolve().parent, pathlib.Path(sys.argv[1]).resolve()
OLD = HERE.parents[2] / 'quality-fixes-2026-12-18'
FINAL = pathlib.Path('G:/strehl-work/finals-2026-12-28-revised/green-scarab-a2-no-grid-mended-r2.tif')
CRUMB = 1911, 2030                                                              # of the upright merge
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

sys.argv = ['scarab-discs.py', 'both-5']
discs = types.ModuleType('discs')
discs.__file__ = str(OLD / 'qf-mends2/scarab-discs.py')
exec(compile((OLD / 'qf-mends2/scarab-discs.py').read_text('utf-8'), discs.__file__, 'exec'), discs.__dict__)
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


control = laid(t)
np.save(TO / 'control.npy', control)
told = {'line 0': opening.line_0(control, {'array': np.load(both.OUT / 'finished-both-5.npy', mmap_mode='r'), 'tiff': both.of_the_file(FINAL, control.shape)}, TO)}
merge = np.rot90(both.tifffile.memmap(both.MIX / 'master.tiff', mode='r'), 1)
opened, whole = opening.opened(t, merge, CRUMB, TO / 'opened')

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


def run(parts, **more):
    codes, k = opened.run(parts, **more)
    first.setdefault('codes', codes)
    return codes, k


both.np.load = lambda name, *a, **k: Lazy(load(name, *a, **k)) if str(name).endswith('finished-both-3.npy') else load(name, *a, **k)
try:
    new = laid(types.SimpleNamespace(run=run))
finally:
    both.np.load = load
np.save(TO / 'open.npy', new)
H = whole[181:181 + len(new)]                                                   # in the frame of the finished picture
np.save(TO / 'hole.npy', H)
told['F'] = opening.place_and_reach(new, control, H, 3)
(TO / 'told.json').write_text(json.dumps(told, indent=1), 'utf-8')
