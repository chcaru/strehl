"""The second look, at the mended head: what a list is called, light of stacks that share the four, and two roads by which a picture leaves.

    python second_look.py SCRIPTS SHOTS ARCHIVED STORE        BENCH_PROGRAM set; SHOTS: the folder of made_stack; ARCHIVED: its shots in archives (archived.py makes them)"""
import gc
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import time
import types
from unittest import mock

import numpy as np

scripts, shots, archived, store = sys.argv[1:5]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402
import importlib                                                       # noqa: E402
thr = importlib.import_module('bench.through')
from bench.history import marks_of                                      # noqa: E402

store = pathlib.Path(store)
store.mkdir(exist_ok=True)


def said(f, n=330):
    try:
        return 'TAKEN: ' + ' '.join(str(f()).split())[:n]
    except Exception as e:
        return f'{type(e).__name__}: ' + ' '.join(str(e).split())[:n]


def altered(w, change):
    to = pathlib.Path(tempfile.mkdtemp(prefix='altered-', dir=store)) / 'one'
    shutil.copytree(w.folder, to)
    about = json.loads((to / 'window.json').read_text())
    change(about)
    (to / 'window.json').write_text(json.dumps(about))
    (to / 'window.sha256').write_text(hashlib.sha256((to / 'window.json').read_bytes()).hexdigest())
    return to


print('A. WHAT A LIST IS CALLED')
m = b.made_stack(shots)
at = m.places['pit']
plain, arch = (b.window(f, at=at, size=200, store=store) for f in (m.stack, archived))
one, two = json.loads(json.dumps(plain.about['stack'])), json.loads(json.dumps(arch.about['stack']))
for name, w in {'plain': plain, 'in archives': arch, 'mixed, by plane': b.window(altered(plain, lambda a: a.update(stack=[(one, two)[k % 2][k] for k in range(len(one))])), store=store),
                'mixed, in one plane': b.window(altered(plain, lambda a: a.update(stack=[p[:2] + q[2:] for p, q in zip(one, two)])), store=store),
                'one plane named': b.window(altered(plain, lambda a: a.update(stack=one[:1])), store=store)}.items():
    print(f'  {name}: marks {w.marks}; finish {b.finish(w).marks}; fill said {repr(w).splitlines()[1:][:1]}')
    k = {} if w.stack else {'stack': m.stack}
    for how, kw in {'': {}, 'shots=True': {'shots': True}, 'shots=False': {'shots': False}}.items():
        try:
            L = b.lost(w, at, size=96, **kw, **({} if kw.get('shots') is False else k))
            print(f'    lost {how or "with neither word"}: {L.answer}, read from {L.read}')
        except Exception as e:
            print(f'    lost {how or "with neither word"}: {type(e).__name__}: {str(e)[:200]}')
for name, s in {'nought': [], 'an empty plane among others': one[:1] + [[]], 'arrays': ['arrays', 'ab' * 32]}.items():
    print(f'  {name}:', said(lambda: b.window(altered(plain, lambda a: a.update(stack=s)), store=store).marks))

lot = np.random.default_rng(1)
W, H = 400, 300
truth = 1000 + 300 * lot.random((H // 4, W // 4)).repeat(4, 0).repeat(4, 1)[..., None] * np.ones(3)
planes = [np.float32(truth.mean() + (truth - truth.mean()) / (1 + abs(k - 4)) + 20 * lot.standard_normal(truth.shape)) for k in range(9)]
kw = dict(noise=20, white=14848, store=store)
files = store / 'files'
files.mkdir(exist_ok=True)
import tifffile                                                         # noqa: E402
for k, p in enumerate(planes):
    tifffile.imwrite(files / f'DSC{k:05d}.ARW.tif', p, photometric='rgb')
as_files = b.stack_from([str(files / f'DSC{k:05d}.ARW.tif') for k in range(9)], **kw)
print('  arrays from files that are named as a camera names them:', as_files.marks, repr(as_files).splitlines()[1][:80])
moved = store / 'DSC-stack'
if not moved.exists():
    shutil.copytree(as_files.folder, moved)
print('  the same in a folder named so:', b.window(moved, store=store).marks)
print('  lost of it:', said(lambda: b.lost(as_files, (200, 150), size=96), 90), '| shots=True:', said(lambda: b.lost(as_files, (200, 150), size=96, shots=True), 90))

print('B. LIGHT OF ANOTHER STACK')
w = b.stack_from(planes, **kw)
for name, f in {'itself': lambda: b.fold(w), 'other order': lambda: b.fold(b.stack_from(planes[::-1], **kw)), 'two planes changed over': lambda: b.fold(b.stack_from([planes[1], planes[0], *planes[2:]], **kw)),
                'one plane fewer': lambda: b.fold(b.stack_from(planes[:-1], **kw)), 'one more': lambda: b.fold(b.stack_from([*planes, planes[0] + 1], **kw)),
                'its light 2 columns to the side': lambda: b.fold(b.stack_from([np.roll(p, 2, 1) for p in planes], **kw)),
                'float64 of the same': lambda: b.fold(b.stack_from([p.astype(float) for p in planes], **kw)),
                'another noise': lambda: b.fold(b.stack_from(planes, **kw | {'noise': 5})), 'other shares': lambda: b.fold(b.stack_from(planes, share=[.5, .2], **kw)),
                'five planes a piece': lambda: b.fold(b.stack_from(planes, pieces=5, **kw)), 'planes 2 to 5 of itself': lambda: b.fold(w, planes=range(2, 6)),
                'a place of itself': lambda: b.fold(b.window(w.folder, at=(200, 150), size=200, store=store)),
                "a camera's": lambda: b.fold(plain)}.items():
    a = f()
    print(f'  {name}:', said(lambda: b.finish(w, light=a).marks, 200))
print("  its light given to a camera's window:", said(lambda: b.finish(plain, light=b.fold(w)).marks, 200))
v, u = (b.window(w.folder, at=q, size=160, store=store) for q in ((120, 120), (240, 160)))
print('  one place given to another of one size:', said(lambda: b.finish(v, light=b.fold(u)).marks, 200))

print('C. THE TWO ROADS')
S = b.stack(w.folder)
print('  the print of the photograph:', ' | '.join(repr(S).splitlines()))
print('  the print of the finish:', repr(b.finish(w)))
out = pathlib.Path(tempfile.mkdtemp(prefix='roads-', dir=store))
for kind in ('tiff', 'png'):
    file = pathlib.Path(b.develop(S, {'exposure': .3}, out=out / f'whole.{kind}').file) if kind == 'tiff' else out / 'whole.png'
    if kind == 'png':
        import cv2
        cv2.imwrite(str(file), cv2.imread(str(out / 'whole.tiff'), -1))
    r = said(lambda: b.retouch(str(file), (200, 150, 12), out=str(out / f'mended-{kind}.{kind}'), why='a try', accept=[]), 400)
    made = out / f'mended-{kind}.{kind}'
    print(f'  retouch of a {kind}:', r[:200])
    if made.is_file():
        words = tifffile.imread(made).shape and sys.modules['bench.arrays'].of_files([made]) if kind == 'tiff' else 'no words'
        note = (out / f'mended-{kind}.retouch.json').read_text('utf-8')
        print('    in its record:', 'camera' in note, '; marks_of:', said(lambda: (list(marks_of(str(made))), marks_of(str(made)).unknown)), '; its own words:', words)
print('  marks_of the file that develop wrote:', said(lambda: list(marks_of(str(out / 'whole.tiff')))), '; its own words:', sys.modules['bench.arrays'].of_files([out / 'whole.tiff']))
alone = out / 'alone'
alone.mkdir()
shutil.copyfile(out / 'whole.tiff', alone / 'whole.tiff')
print('  that file without its record: its own words:', sys.modules['bench.arrays'].of_files([alone / 'whole.tiff']))
print('  the same road for a camera\'s picture with a mark:')
C = b.stack('made')
b.develop(lambda p: p.light * .9, like=C, out=out / 'camera.tiff')
r = said(lambda: b.retouch(str(out / 'camera.tiff'), (200, 150, 12), out=str(out / 'camera-mended.tiff'), why='a try', accept=[]), 100)
print('   ', r, '; marks before', said(lambda: list(marks_of(str(out / 'camera.tiff')))), '; after', said(lambda: list(marks_of(str(out / 'camera-mended.tiff')))))

base = object.__new__(thr.Through)
base.S, base._folder, base._freed, base._matrices, base.finish = S, store, False, {}, types.SimpleNamespace(name='any')
np.save(store / 'held.npy', np.zeros((H, W), bool))
heard = {}


def run(self, parts, folder=None, freed=False):
    return np.zeros((H, W, 3), np.uint16), 0


(store / 'told.json').write_text(json.dumps({'corner': [0, 0], 'same': True}))
for name, light in {'finished light': b.finish(w, light=b.fold(w)), 'a bare merge': b.fold(w), 'one plane by number': 4}.items():
    with mock.patch.object(thr.Through, 'run', run), mock.patch.object(thr.Through, '_matrix', lambda self, w: np.eye(3, dtype=np.float32)):
        print(f'  Through.lay, {name}:', said(lambda: base.lay((w, light, (200, 150, 20)), bare=name != 'finished light').marks, 300))

print('D. PAGES THAT ONLY THE COLLECTOR FREES')
import psutil                                                           # noqa: E402
me = psutil.Process()
for name, off in {'the collector as it is': False, 'the collector off': True}.items():
    gc.collect()
    gc.disable() if off else gc.enable()
    rows = []
    for k in range(40):
        with b.compose(C, f'try-{off}-{k}', page=(80, 80)) as c:
            c.pane('photograph', C, box=(10, 10, 60, 60))
        c.write(store / f'try-{off}-{k}-{time.time_ns()}.png')
        del c
        i = me.memory_info()
        rows.append((i.private / 1e6, len(me.open_files()), me.num_handles()))
    print(f'  {name}: private MB, open files, handles after 1, 10, 20, 40 pages:', *[tuple(round(v) for v in rows[q]) for q in (0, 9, 19, 39)])
gc.enable()
print('  after one collection:', gc.collect(), round(me.memory_info().private / 1e6), len(me.open_files()), me.num_handles())
