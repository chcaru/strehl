"""What the survey's 1/25 s shots hold where the 1.3 s stack burns out (task: could they be highlight frames?).

    python -I shortframes.py <out txt> <out npz> <x,y in the master> [...]

The survey took a 1/25 s shot at every second position of the 45-unit sweep, so every even plane of the 141 (counting
from 0) has one. For each burnt place: follow the picture point into the 1.3 s frames (placement table of qf-closeupp0,
coverage 0.9444), take the plane whose raw 16 x 16 sites are the most pinned or brightest there, then read the 1/25 s
frame of that plane or its nearest neighbour. Values in DN over black (512); the 1.3 s frames pin at 16383 - 512 = 15871.
Control: well-exposed sites near by must read the shutter ratio (1.3 s x 25 = 32.5) between the two.
"""
import csv, json, pathlib, subprocess, sys, tempfile
sys.dont_write_bytecode = True
import numpy as np, rawpy
Q = pathlib.Path('C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0')
sys.path.insert(0, str(Q / 'scripts'))
import ownscore as O
O.TOOL = r'C:\strehl-scratch\impl\qf-closeupfinish\bin\strehl-raw-archive.exe'
out, npz, *pts = sys.argv[1:]
pts = [tuple(float(v) for v in p.split(',')) for p in pts]
S = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night11/calibration/A5-survey-stack-1797590217326-115392')
rows = list(csv.DictReader(open(Q / 'tables/placement/svp-frames.csv')))
W, H, K = 9504, 6336, 0.9444
name = {}
for l in open(S / 'events.jsonl', encoding='utf-8'):
    e = json.loads(l)
    if e['event'] == 'capture_buffered':
        d = e['data']; name[(d['target'], d['exposure']['shutter'])] = d['response']['files'][0]['name']
LONG, SHORT = 851978, 65561


def raw(n):
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/qf-closeupfinish/work') as t:
        subprocess.run([O.TOOL, 'restore', str(S / (n + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / n)) as r:
            return r.raw_image[20:20 + H, 32:32 + W].astype(np.int32).copy() - 512


def at(p, i):
    r = rows[i]; s, tx, ty = 1 + float(r['g']), float(r['tx']), float(r['ty'])
    x, y = ((v + .5 - c / 2) * K * s + 2 * t + c / 2 - .5 for v, c, t in ((p[0], W, tx), (p[1], H, ty)))
    return int(round(x)) & ~1, int(round(y)) & ~1


N = 12
box = lambda a, x, y: a[y - N:y + N, x - N:x + N]
L, best = [], {p: (-1, None, None) for p in pts}
shorts = {}
for i in range(141):
    a = raw(name[(55837 + 45 * i, LONG)])
    b = raw(name[(55837 + 45 * i, SHORT)]) if i % 2 == 0 else None
    for p in pts:
        x, y = at(p, i); c = box(a, x, y)
        score = float((c > 15000).sum()) * 1e6 + float(np.sort(c, axis=None)[-20:].mean())
        if score > best[p][0]:
            best[p] = (score, i, c.copy())
        if b is not None:
            shorts[(p, i)] = box(b, x, y).copy()
keep = {}
for p in pts:
    _, i, c = best[p]
    j = min((k for k in range(0, 141, 2)), key=lambda k: (abs(k - i), k))
    s = shorts[(p, j)]
    keep['%d_%d_long' % p], keep['%d_%d_short' % p] = c, s
    q = (c > 1500) & (c < 9000) if i == j else np.zeros(c.shape, bool)
    col = {}
    for n, (oy, ox) in dict(R=(0, 0), G1=(0, 1), G2=(1, 0), B=(1, 1)).items():
        cc, ss = c[oy::2, ox::2], s[oy::2, ox::2]
        col[n] = '%s pinned %d, short max %d' % (n, (cc >= 15300).sum(), ss.max())
    L.append('(%d, %d): brightest in plane %d; 1/25 s shot of plane %d (%d unit(s) of 45 away); 1.3 s sites pinned %d of %d; %s; ratio on mid sites %s' % (
        *p, i, j, abs(i - j), (c >= 15300).sum(), c.size, '; '.join(col.values()), '%.1f' % np.median(c[q] / np.maximum(s[q], 1)) if q.sum() > 8 else '-'))
    print(L[-1], flush=True)
np.savez(npz, **keep)
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
