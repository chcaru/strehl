"""qf-closeupp0: the frame's scale against focus, measured without the engine, for the plant's curvature.

    python -I pairscale.py <capture or arm> <out csv> [every=K] [shutter=S] [first=P] [lo=F] [hi=F]

Neighbouring planes only (every K-th plane of the capture, member 1 of the last base group). Tiles of 256 half-resolution
px in focus on both planes (ownscore.py's energy rule, over the seven nearest planes), shift by phase correlation of the
fine band, then a robust fit of scale, rotation and shift to the tiles (soft L1). A pair needs 12 tiles spread over at
least 1,200 px. Slope of the pair = fitted ln(scale) / focus step, positive as the engine writes it (reference -> frame).
"""
import json
import pathlib
import sys

import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import least_squares

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ownscore as O  # noqa: E402

T = O.T


def get(a):
    b = O.green(*a)
    return b.astype(np.float16), O.energy(b)


def names(d, shutter):
    last = {}
    for x in open(pathlib.Path(d) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(x)
        if e['event'] == 'capture_buffered' and e['data'].get('tier', 'base') == 'base':
            q = e['data']
            if shutter and q['exposure']['shutter'] != shutter:
                continue
            f = min(q['response']['files'], key=lambda f: f['member_index'])
            last[q['target']] = f['name']
    return last


def pair(a, b, ok):
    r = []
    for ty, tx in np.argwhere(ok):
        sl = np.s_[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T]
        dx, dy = O.shift(a[sl], b[sl])
        r.append((tx * T + T / 2 - 0.5 - O.PW / 2, ty * T + T / 2 - 0.5 - O.PH / 2, dx, dy))
    r = np.array(r)
    if len(r) < 12:
        return None
    r = r[np.hypot(r[:, 2], r[:, 3]) < 25]
    if len(r) < 12 or max(np.ptp(r[:, 0]), np.ptp(r[:, 1])) < 1200:
        return None
    x, y, dx, dy = r.T

    def f(p):
        return np.r_[p[0] * x * 1e-3 - p[1] * y * 1e-3 + p[2] - dx, p[1] * x * 1e-3 + p[0] * y * 1e-3 + p[3] - dy]
    s = least_squares(f, [0, 0, np.median(dx), np.median(dy)], loss='soft_l1', f_scale=0.15)
    e = np.hypot(*f(s.x).reshape(2, -1))
    return s.x[0] * 1e-3, s.x[1] * 1e-3, s.x[2], s.x[3], len(r), np.median(e)


def main(d, out, *opts):
    o = dict(x.split('=', 1) for x in opts)
    fr = names(d, int(o['shutter']) if 'shutter' in o else None)
    pos = [p for p in sorted(fr) if float(o.get('lo', 0)) <= p <= float(o.get('hi', 1e9))]
    pos = pos[int(o.get('first', 1)) - 1::int(o.get('every', 1))]
    bs, es, rows = {}, [], []
    with ProcessPoolExecutor(6) as ex:
        E = []
        jobs = ex.map(get, [(d, fr[p]) for p in pos])
        for k, (b, e) in enumerate(jobs):
            bs[k] = b
            E.append(e)
            if k >= 4:                      # pair (k-4, k-3) has planes to both sides by now
                rows.append((k - 4,) + tuple(one(bs, E, k - 4) or (np.nan,) * 6))
                del bs[k - 4]
        for i in range(max(0, len(pos) - 4), len(pos) - 1):
            rows.append((i,) + tuple(one(bs, E, i) or (np.nan,) * 6))
    with open(out, 'w', newline='\n') as fh:
        fh.write('focus,next,g,rot,tx,ty,tiles,resid\n')
        for r in rows:
            fh.write('%d,%d,%.6e,%.6e,%.4f,%.4f,%s,%.3f\n' % (pos[r[0]], pos[r[0] + 1], *r[1:5], '%.0f' % r[5], r[6]))
    a = np.array([(pos[r[0]], pos[r[0] + 1], r[1], r[5]) for r in rows])
    s = np.log1p(a[:, 2]) / (a[:, 1] - a[:, 0])
    good = np.isfinite(s)
    print('%s: %d pairs, %d fitted; slope a unit median %.3e, by third %s' % (pathlib.Path(d).name, len(a), good.sum(),
          np.nanmedian(s), ' '.join('%.3e' % np.nanmedian(q) for q in np.array_split(s, 3))))


def one(bs, E, i):
    lo, hi = max(0, i - 3), min(len(E), i + 5)
    best = np.max(E[lo:hi], 0)
    ok = (E[i] >= 0.5 * best) & (E[i + 1] >= 0.5 * best) & (best > 6 * np.percentile(best, 5))
    return pair(bs[i].astype(np.float32), bs[i + 1].astype(np.float32), ok)


if __name__ == '__main__':
    main(*sys.argv[1:])
