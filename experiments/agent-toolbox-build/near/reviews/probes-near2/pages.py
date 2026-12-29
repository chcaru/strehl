"""Sentences of the new pages against the code, on made light: python -B pages.py"""
import contextlib
import importlib
import io
import pathlib
import sys
import tempfile
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import os                                                                       # noqa: E402
sys.path.insert(0, os.environ.get('PROBE_BENCH', str(pathlib.Path(__file__).resolve().parents[5] / 'scripts')))
T = importlib.import_module('test-bench-near')
import bench                                                                    # noqa: E402
np, N, HAIR, DEEP = T.np, T.N, T.HAIR, T.DEEP
C = T.Speck
C.setUpClass()
one = C('high')
w, true, broken = C.w, C.true, one.broken()
reads = []
both = type(w)._both
type(w)._both = lambda self, k: (reads.append(k), both(self, k))[1]
f = bench.fallen(broken, true, shots=w)
print('fallen, one way: lights', f.counts, '; planes', len(w.numbers), 'reads of a plane', len(reads))
reads.clear()
mixed = true.copy()
mixed[90:150, 270:330] = np.median(true[90:150, 270:330], (0, 1))
f = bench.fallen(broken, mixed, shots=w)
print('fallen, lights fell and were added:', f.counts, '; reads of a plane', len(reads))
reads.clear()
s = bench.sharpest(w)
print('sharpest: reads of a plane', len(reads))
type(w)._both = both
# nearer: is it blind when a control passes at over a tenth of FEW places? The page: "Where a control passes at over a tenth of the places the answer is .blind, and every place says cannot tell"
from bench.nearer import Nearer                                                 # noqa: E402
for n in (4, 10, 20):
    for p in (1, 2, 3):
        t = Nearer([{'x': 0, 'y': 0, 'plane': 1, 'answer': 'nearer', 'q': .3, 'far': 1., 'blurred': .5 if k < p else 1.} for k in range(n)])
        print(f'{p} of {n} pass: blind {t.blind}, {t.count}')
# one entry, and the shot given as its own reference, in every form
shot = bench.sharpest(w, at=[(*HAIR, 34)], into=broken)
for name, call in (('nearer(shot, shot)', lambda: bench.nearer(shot, shot, [(*HAIR, 34)], shots=w)), ('nearer(merge, shot), list of one', lambda: bench.nearer(broken, shot, [(*HAIR, 34)], shots=w)),
                   ('nearer(merge, shot), the shots as places', lambda: bench.nearer(broken, shot, shot, shots=w)), ('nearer(shot, merge)', lambda: bench.nearer(shot, broken, (*HAIR, 34), shots=w)),
                   ('nearer, bytes and no referee', lambda: bench.nearer(T.SHOW(broken), T.SHOW(true), (*HAIR, 34), shots=w)), ('fallen(shot, shot)', lambda: bench.fallen(shot, shot, shots=w)),
                   ('nearer(merge, true), sharp= a bare merge', lambda: bench.nearer(T.SHOW(broken), T.SHOW(true), (*HAIR, 34), shots=w, sharp=shot))):
    try:
        got = call()
        print(name + ':', got.count if hasattr(got, 'count') else got.counts, repr(got)[:110].replace('\n', ' '))
    except Exception as why:
        print(name + ': refused,', type(why).__name__, str(why)[:130])
C.tearDownClass()
