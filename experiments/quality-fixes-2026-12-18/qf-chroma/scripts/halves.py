"""qf-chroma: colour noise measured as a temporal quantity, from the fold's two half-stacks (odd and even
folded frames), the like-for-like measure AGENTS asks for (spatial deviation carries scene structure).

The diagnostic build (`halves-dump.patch`, never on the branch) writes each half as the write develops it
before the restoration and the chroma filter: normalised camera RGB, `w x h x 3` little-endian f32. Each filter
(the product's smoothing and this lane's guided filters, Python mirrors) runs on each half; the noise of an arm
is the rms of the OKLab a, b difference between its two halves' outputs over sqrt 2 (x100), on the raw master's
classes. Structure common to both halves cancels; what the two halves' frames disagree on (noise, and their
small differences of focus and placement) is what remains, for every arm alike.

    python halves.py --a <half-a.f32> --b <half-b.f32> --raw <raw master> --log <render log> --w W --h H
                     [--mirror guided:<k> ...] [--win x,y,s ...] [--whole --tile 512]
"""
import argparse

import numpy as np

import chromalib as L

ap = argparse.ArgumentParser()
ap.add_argument('--a', required=True)
ap.add_argument('--b', required=True)
ap.add_argument('--raw', required=True)
ap.add_argument('--log', required=True)
ap.add_argument('--w', type=int, required=True)
ap.add_argument('--h', type=int, required=True)
ap.add_argument('--mirror', action='append', default=[])
ap.add_argument('--gain', type=float, default=0.404)
ap.add_argument('--floor', type=float, default=1.33)
ap.add_argument('--dn', type=float, default=14848.0)
ap.add_argument('--win', action='append', default=[])
ap.add_argument('--hair', default='4550,4550')
ap.add_argument('--whole', action='store_true')
ap.add_argument('--tile', type=int, default=512)
a = ap.parse_args()
W, H = a.w, a.h
ha = np.memmap(a.a, dtype='<f4', mode='r', shape=(H, W, 3))
hb = np.memmap(a.b, dtype='<f4', mode='r', shape=(H, W, 3))
white, black = L.baseline(a.raw)
c = L.cam_from_out(a.log)
ci = np.linalg.inv(c)
specs = ['raw:0', 'smooth:0'] + a.mirror
assert L.shape(a.raw)[:2] == (H, W), (L.shape(a.raw), H, W)


def run(spec, cam):
    kind, k = spec.split(':')
    if kind == 'raw':
        return cam
    if kind == 'smooth':
        return L.smooth_chroma(cam)
    return L.guided(cam, a.dn, a.gain, a.floor, float(k), dark_only=kind.startswith('guided-dark'), ratio=kind.endswith('ratio'))


def measure(x, y, s, t, hair=False):
    pad = 8
    x0, y0 = max(x - pad, 0), max(y - pad, 0)
    x1, y1 = min(x + s + pad, W), min(y + t + pad, H)
    A = np.asarray(ha[y0:y1, x0:x1], np.float32)
    B = np.asarray(hb[y0:y1, x0:x1], np.float32)
    sl = (slice(y - y0, y - y0 + t), slice(x - x0, x - x0 + s))
    r = L.read_crop(a.raw, x, y, s, t).astype(np.float64)
    cl = L.classes(r, r @ c.T, white, black)
    if hair:
        cl['hair'] = cl['lit']
    out = {}
    for spec in specs:
        la = L.oklab((run(spec, A).astype(np.float64) @ ci.T)[sl])
        lb = L.oklab((run(spec, B).astype(np.float64) @ ci.T)[sl])
        d = (la - lb) * 100 / np.sqrt(2)
        for name in ('bright', 'dark', 'flat', 'lit', 'hair'):
            if name in cl and cl[name].sum() >= 20:
                m = cl[name]
                out[(spec, name)] = (int(m.sum()), float(np.sqrt((d[..., 1][m] ** 2).mean())),
                                     float(np.sqrt((d[..., 2][m] ** 2).mean())))
    return out


wins = [tuple(map(int, w.split(','))) for w in (a.win or ['2000,1700,400', '4950,2250,400', '4550,4550,400',
                                                           '6140,1856,400', '4800,5900,400'])]
hair = tuple(map(int, a.hair.split(',')))
print('temporal colour noise (OKLab a/b x100, rms of the halves difference / sqrt 2) on the raw master\'s classes')
for (x, y, s) in wins:
    o = measure(x, y, s, s, hair=(x, y) == hair)
    print('\nwindow (%d, %d) %d px' % (x, y, s))
    for name in ('bright', 'dark', 'flat', 'lit', 'hair'):
        if ('smooth:0', name) not in o:
            continue
        n, da, db = o[('smooth:0', name)]
        row = ['%s %.3f/%.3f (x%.2f/x%.2f)' % (spec, o[(spec, name)][1], o[(spec, name)][2],
                                                o[(spec, name)][1] / da, o[(spec, name)][2] / db) for spec in specs]
        print('  %-6s %6d px: %s' % (name, n, '; '.join(row)))
if a.whole:
    T = a.tile
    acc = {}
    for ty in range(0, H, T):
        for tx in range(0, W, T):
            o = measure(tx, ty, min(T, W - tx), min(T, H - ty))
            for (spec, name), (n, va, vb) in o.items():
                s0 = acc.setdefault((spec, name), [0, 0.0, 0.0])
                s0[0] += n
                s0[1] += n * va * va
                s0[2] += n * vb * vb
        print('rows %d of %d' % (min(ty + T, H), H), flush=True)
    print('\nWHOLE FRAME (tiles of %d px)' % T)
    for name in ('bright', 'dark', 'flat', 'lit'):
        if ('smooth:0', name) not in acc:
            continue
        n, sa, sb = acc[('smooth:0', name)]
        da, db = np.sqrt(sa / n), np.sqrt(sb / n)
        row = []
        for spec in specs:
            m, qa, qb = acc[(spec, name)]
            qa, qb = np.sqrt(qa / m), np.sqrt(qb / m)
            row.append('%s %.3f/%.3f (x%.2f/x%.2f)' % (spec, qa, qb, qa / da, qb / db))
        print('  %-6s %9d px: %s' % (name, n, '; '.join(row)))
