"""The five faults of main on inputs of my own, and the nearest thing that nobody planted. On made light, no program: PROBE_BENCH=<scripts of main or of the head> python -B nearest.py"""
import contextlib
import importlib
import io
import os
import pathlib
import sys
import tempfile
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
sys.path.insert(0, os.environ.get('PROBE_BENCH', str(pathlib.Path(__file__).resolve().parents[5] / 'scripts')))
T = importlib.import_module('test-bench-near')
import bench                                                                    # noqa: E402
from bench import lost, near                                                    # noqa: E402
np, cv2, N, HAIR = T.np, T.cv2, T.N, T.HAIR
FLAT = np.float32((300, 600, 250))
tmp = tempfile.TemporaryDirectory(dir=os.environ['TEMP'])
room = pathlib.Path(tmp.name)
spots = {'one px': [(0, 0)], 'two px': [(0, 0), (0, 1)], 'three px': [(0, 0), (0, 1), (1, 0)], 'nine px': [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]}
y, x = 215, 124


def high(a, c):
    i, j = np.indices((N, N))
    r = np.hypot(i - y, j - x)
    a = cv2.GaussianBlur(np.float32(a[..., c]), (0, 0), .01) if False else np.float32(a[..., c])
    k = lambda di, dj: a[np.hypot(i - y - di, j - x - dj) < 1.3].mean() - a[(np.hypot(i - y - di, j - x - dj) > 2.8) & (np.hypot(i - y - di, j - x - dj) < 5.6)].mean()
    return max(k(di, dj) for di in (-1, 0, 1) for dj in (-1, 0, 1))


class Box(T.Windows):
    def runTest(self):
        pass


print('bench', pathlib.Path(bench.__file__).parents[1])
for colour, c, up in () if 'marks' in sys.argv else (('red', 0, 500), ('green', 1, 500), ('blue', 2, 500), ('green', 1, 160)):
    for name, px in spots.items():
        planes, true = T.animal()
        s = np.zeros((N, N), np.float32)
        for a, b in px:
            s[y + a, x + b] = up
        for k, p in enumerate(planes):
            p[..., c] += T.soft(s, .9 * abs(k - 22))
        true[..., c] += s
        box = Box()
        box.w = T.kept(room / f'{colour}{up}-{name[:3]}', planes, true)
        broken = true.copy()
        hx, hy = HAIR
        broken[hy - 6:hy + 7, hx - 36:hx + 37] = FLAT
        out = []
        found = lost(box.w, at='grid', master=broken)
        for how, inside in (('lost', found), ('a list of one', [(hx, hy, 34)]), ('a list of one with its plane', [(hx, hy, 34, 30)]), ('one place', (hx, hy, 34))):
            with contextlib.redirect_stdout(io.StringIO()):
                m = box.mend(inside, broken)
            told = [q for q in (*getattr(m, 'spared', ()), *getattr(m, 'dimmed', ())) if np.hypot(q.x - x, q.y - y) < 2.5 and q.colour == colour]
            kept_ = high(m.light, c) / high(broken, c)
            out.append(f'{how}: {kept_:.2f}{" named" if told else ""}' + ('' if kept_ >= .9 or told else '  <-- LOST WITHOUT A WORD' + (f' (others {m.others})' if hasattr(m, 'others') else '')))
        print(f'{colour} {up}, {name}: ' + '; '.join(out), flush=True)

# a merge with a mark that is wrong and not missing: finished light of another place of the same size
from unittest import mock                                                       # noqa: E402
F = T.ThroughAFinish
try:
    F.setUpClass()
    f = F('test_the_merges_own_light_gives_the_same_pixels')
    f.setUp()
    print('window', f.w.shape, f.w.where(0, 0))
    from bench.finish import Finish
    f.w.about['stack'] = {'made': 1}                                          # as a real window says it
    here = Finish.__new__(Finish)
    here.light, here.marks, here._w = np.array(f.w.whole, np.float32), [], f.w
    here._place_of = (*bench._whose(f.w)[:3], (999, 999, *bench._whose(f.w)[3][2:]))
    try:
        got = f.t.lay((f.w, here, (60, 60, 20)))
        print('finished light that remembers another place was laid; its marks:', got.marks)
    except Exception as why:
        print('refused:', type(why).__name__, str(why)[:200])
    other = bench.Folded.__new__(bench.Folded)
    other.light, other._place_of = np.array(f.w.whole, np.float32), here._place_of
    for what, call in (('fallen', lambda: bench.fallen(other, f.w.whole, shots=f.w)), ('nearer', lambda: bench.nearer(other, f.w.whole * 1.1, (60, 60, 20), shots=f.w)),
                       ('lost at the grid', lambda: lost(f.w, at='grid', master=other))):
        try:
            print(what, 'took a merge that remembers another place:', repr(call())[:90])
        except AttributeError as why:
            print(what, 'not there', why)
        except Exception as why:
            print(what, 'refused:', type(why).__name__, str(why)[:160])
finally:
    with contextlib.suppress(Exception):
        F.tearDownClass()
tmp.cleanup()
