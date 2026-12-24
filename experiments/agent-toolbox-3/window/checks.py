"""The lane's checks on one kept window.   python -B checks.py <kept folder> <program> whole|both|leave|direct

whole   the fold on the card against the whole render, by distance from the cut edge
both    card against processor
leave   each of the pieces left out on purpose, against the whole render, by distance
direct  the same on the place itself, and against the complete fold
"""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench

kept, program, what = sys.argv[1:4]
w = bench.Window(kept, program).wide          # everything kept


def against_whole(a, name):
    """|fold - whole| by distance to the nearest CUT edge, all colours. Pixels the fold lacks
    (a corner left out) are not asked for."""
    d = np.abs(a.light - whole)
    print('%-22s' % name, end='')
    edges = (0, 128, 256, 384, 640, 896, 10 ** 7)
    for lo, hi in zip(edges, edges[1:]):
        m = (far >= lo) & (far < hi)
        v = d[m]
        print('  >=%d: med %.3f p99 %.2f p99.9 %.2f max %.1f' % (lo, np.median(v), np.percentile(v, 99), np.percentile(v, 99.9), v.max()) if v.size else '  none', end='')
    print(flush=True)
    return d


whole = w.whole
h, wd = whole.shape[:2]
x, y = w.where(0, 0)
W, H = (w._size[1], w._size[0]) if w.turn % 2 else w._size
i, j = np.mgrid[:h, :wd]
inf = np.full((h, wd), 10 ** 6)
far = np.minimum.reduce([inf if y == 0 else i, inf if y + h == H else h - 1 - i, inf if x == 0 else j, inf if x + wd == W else wd - 1 - j])
print('window', w.shape, 'at', (x, y), 'of', (W, H), 'planes', len(w.frames), 'DN median of the whole', np.median(whole))
if what == 'whole':
    d = against_whole(bench.fold(w), 'as filled')
    m = np.where(far[..., None] >= 896, d, 0)
    p = np.unravel_index(m.argmax(), m.shape)
    print('worst at', w.where(*p[:2]), 'colour', p[2], m[p], 'DN')
if what == 'both':
    a = bench.fold(w, on='both')
    print('equal', a.equal, json.dumps(a.about['differ']), a.said.strip().splitlines()[-3:])
if what == 'leave':
    against_whole(bench.fold(w), 'nothing left out')
    for q in sys.argv[4:] or ('gate', 'noise', 'corner', 'sizes', 'pieces'):
        wide, w2 = w, w
        if q == 'corner':          # the fold starts further in: compare the place, not the border
            w2 = bench.Window(kept, program)
        a = bench.fold(w2, leave_out=q)
        if w2 is w:
            against_whole(a, 'without ' + q)
        else:
            for n, b in (('the place, whole', bench.fold(w2)), ('the place, ' + q, a)):
                v = np.abs(b.light - w2.whole)
                print('%-22s  med %.3f p99 %.2f p99.9 %.2f max %.1f' % (n, np.median(v), np.percentile(v, 99), np.percentile(v, 99.9), v.max()))
if what == 'direct':
    # What each piece changes: fold with it left out against the complete fold, at the place itself.
    p = bench.Window(kept, program)
    full, there = bench.fold(p), p.whole
    line = lambda n, v: print('%-24s p99 %.3f p99.9 %.2f max %.1f DN; over 1 DN: %.4f %% of values; any change: %.3f %%' % (n, np.percentile(v, 99), np.percentile(v, 99.9), v.max(), 100 * (v > 1).mean(), 100 * (v > 0).mean()), flush=True)
    line('complete, to the whole', np.abs(full.light - there))
    for q in ('gate', 'noise', 'corner', 'sizes', 'pieces'):
        a = bench.fold(p, leave_out=q)
        line('no %s, to the whole' % q, np.abs(a.light - there))
        line('no %s, to complete' % q, np.abs(a.light - full.light))
        c = [None if x is None or y is None else round(float(np.abs(x - y).mean()), 5) for x, y in zip(a.chosen, full.chosen)]
        print('    mean change of what the gate decided, by size', c, flush=True)
