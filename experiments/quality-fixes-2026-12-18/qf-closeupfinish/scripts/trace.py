"""Is a bright dot a particle hit in one frame, or a thing that stays? After qf-closeupp0's dots.py.

    python -I trace.py <out txt> <x,y in the master> [...]

Each picture point is followed through all 141 raw frames (placement table of qf-closeupp0, coverage 0.9444, the same map:
the master is the same file). In every frame: the brightest excess of a site within 6 px of the point over the median of the
5 x 5 sites of its own colour, in DN over black. HIT: over 60 DN (or a third of the strongest) in one frame only, and that
sensor site quiet in the frames beside it. STAYS: seen in several frames (dust, a hair, a scale or a glint)."""
import csv, json, pathlib, subprocess, sys, tempfile
sys.dont_write_bytecode = True
import numpy as np, rawpy
from scipy.ndimage import median_filter
Q = pathlib.Path('C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0')
TOOL = r'C:\strehl-scratch\impl\qf-closeupfinish\bin\strehl-raw-archive.exe'
F = pathlib.Path('C:/strehl-scratch/impl/qf-closeupfinish/capture/glitter-weevil-close-up')
out, *pts = sys.argv[1:]
pts = [tuple(float(v) for v in p.split(',')) for p in pts]
rows = list(csv.DictReader(open(Q / 'tables/placement/svp-frames.csv')))
W, H, K = 9504, 6336, 0.9444


def raw(i):
    n = 'frame-%06d.ARW' % (i + 1)
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/qf-closeupfinish/work') as t:
        subprocess.run([TOOL, 'restore', str(F / (n + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / n)) as r:
            return r.raw_image[20:20 + H, 32:32 + W].astype(np.int32).copy() - 512


def excess(a):
    e = np.empty(a.shape, np.float32)
    for y in (0, 1):
        for x in (0, 1):
            p = a[y::2, x::2]; e[y::2, x::2] = p - median_filter(p, 5)
    return e


def at(p, i):
    r = rows[i]; s, tx, ty = 1 + float(r['g']), float(r['tx']), float(r['ty'])
    return tuple((v + .5 - c / 2) * K * s + 2 * t + c / 2 - .5 for v, c, t in ((p[0], W, tx), (p[1], H, ty)))


T = {p: [] for p in pts}
site = {p: [] for p in pts}
for i in range(141):
    a = raw(i)
    for p in pts:
        x, y = at(p, i); x0, y0 = max(int(round(x)) - 26, 0) & ~1, max(int(round(y)) - 26, 0) & ~1
        b = excess(a[y0:y0 + 54, x0:x0 + 54])
        yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]]
        q = np.where((yy + y0 - y) ** 2 + (xx + x0 - x) ** 2 <= 36, b, -1e9)
        j = np.unravel_index(np.argmax(q), q.shape)
        T[p].append(float(q[j])); site[p].append((int(x0 + j[1]), int(y0 + j[0])))
L = []
for p in pts:
    v = np.array(T[p]); o = np.argsort(-v)[:5]; k = int((v > max(30, v.max() / 3)).sum())
    L.append('(%d, %d): %s; frames over a third of the strongest (at least 30 DN): %d; strongest: %s' % (
        *p, 'HIT' if k == 1 else ('STAYS' if k > 2 else 'two frames' if k == 2 else 'faint'), k,
        ', '.join('frame %d %.0f DN at sensor %s' % (i, v[i], site[p][i]) for i in o)))
    print(L[-1], flush=True)
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
