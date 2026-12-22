"""Which raw frames hold a bright dot or a thin line of the picture? After ../qf-closeupfinish/scripts/trace.py.

    python trace.py <out json> <warp map> <coverage> dot:x,y ... line:x0,y0,x1,y1 ...        (picture pixels)

Follows every place through all base frames of pass 1 (four a plane), with the plane's placement from the warp map. In each
frame, the excess of a photosite is its value less the median of the 5 x 5 sites of its own colour, in DN over black.
  dot   the largest excess within 6 px of the place
  line  along the line, every 4 px, the largest excess within 3 px; the number given is the median along the line
ONE FRAME: the strongest frame stands at least 3 times over every other. The capture is only read; each archive is restored
into scratch and removed. Members sit up to about 1.5 px apart, which the search radius covers.
"""
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
from scipy.ndimage import median_filter

C = pathlib.Path('C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651')
W = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish')
TOOL = str(W / 'bin' / 'strehl-raw-archive.exe')
SW, SH = 9504, 6336


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]                                   # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def groups(cap):
    """[(plane, tier, [archive names])] in the order they were taken."""
    out, n = [], 0
    for s in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        if e['event'] == 'capture_buffered':
            f = [x['name'] for x in e['data']['response']['files']]
            out.append((e['data']['ordinal'], e['data'].get('tier') or 'base', f))
    return out


def raw(cap, name):
    with tempfile.TemporaryDirectory(dir=W / 'work') as t:
        subprocess.run([TOOL, 'restore', str(cap / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            return r.raw_image[20:20 + SH, 32:32 + SW].astype(np.int32).copy() - 512


def to_sensor(p, w, cover):
    """Picture pixel to sensor pixel of a plane: similarity in CFA-plane pixels about the frame's centre."""
    ar, ai, bx, by = w
    x, y = (p[0] + .5 - SW / 2) * cover, (p[1] + .5 - SH / 2) * cover
    return ar * x - ai * y + 2 * bx + SW / 2 - .5, ai * x + ar * y + 2 * by + SH / 2 - .5


def excess(a, x, y, r):
    """Largest excess within r px of (x, y) and its site."""
    n = int(r) + 12
    x0, y0 = min(max(int(round(x)) - n, 0) & ~1, SW - 2 * n - 2), min(max(int(round(y)) - n, 0) & ~1, SH - 2 * n - 2)
    b = a[y0:y0 + 2 * n + 2, x0:x0 + 2 * n + 2]
    e = np.empty(b.shape, np.float32)
    for v in (0, 1):
        for u in (0, 1):
            q = b[v::2, u::2]
            e[v::2, u::2] = q - median_filter(q, 5)
    yy, xx = np.mgrid[0:e.shape[0], 0:e.shape[1]]
    e[(yy + y0 - y) ** 2 + (xx + x0 - x) ** 2 > r * r] = -1e9
    j = np.unravel_index(e.argmax(), e.shape)
    return float(e[j]), (int(x0 + j[1]), int(y0 + j[0]))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    out, wmap, cover = sys.argv[1], placements(sys.argv[2]), float(sys.argv[3])
    items = []
    for s in sys.argv[4:]:
        k, v = s.split(':')
        v = [float(q) for q in v.split(',')]
        if k == 'dot':
            items.append((s, 6, [v]))
        else:
            n = int(np.hypot(v[2] - v[0], v[3] - v[1]) // 4)
            items.append((s, 3, [(v[0] + (v[2] - v[0]) * i / n, v[1] + (v[3] - v[1]) * i / n) for i in range(n + 1)]))
    jobs = [(o, m + 1, f) for o, t, fs in groups(C) if t == 'base' for m, f in enumerate(fs)]

    def one(j):
        a = raw(C, j[2])
        row = []
        for _, r, pts in items:
            e = [excess(a, *to_sensor(p, wmap[j[0]], cover), r) for p in pts]
            row.append((float(np.median([q[0] for q in e])), e[len(e) // 2][1]))
        return row
    with ThreadPoolExecutor(6) as ex:
        T = list(ex.map(one, jobs))
    res = []
    for i, (name, _, _) in enumerate(items):
        v = np.array([r[i][0] for r in T])
        o = np.argsort(-v)[:4]
        ratio = float(v[o[0]] / max(v[o[1]], 1))
        res.append(dict(place=name, one_frame=bool(ratio >= 3 and v[o[0]] > 30), ratio=round(ratio, 1), median=round(float(np.median(v)), 1),
                        strongest=[dict(plane=jobs[k][0], shot=jobs[k][1], file=jobs[k][2], dn=round(float(v[k]), 1), site=T[k][i][1])
                                   for k in o]))
        print(name, 'ONE FRAME' if res[-1]['one_frame'] else 'several or faint', 'ratio %.1f' % ratio,
              '; '.join('plane %d shot %d %.0f DN' % (s['plane'], s['shot'], s['dn']) for s in res[-1]['strongest']), flush=True)
    json.dump(res, open(out, 'w', newline='\n'), indent=1)
