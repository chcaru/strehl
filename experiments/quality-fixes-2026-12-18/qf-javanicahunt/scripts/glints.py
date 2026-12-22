"""White glints that turn into coloured patches or gain rings with the 0.6 s groups. Full-picture run, under locked.py.

    python glints.py <out json>
Pieces: pixels of the master WITHOUT the groups over 0.5 of white in any channel, joined, 6 to 3000 px, box grown by 4 px.
White there: over the piece, 1 - (smallest channel sum / largest) under 0.35.
Mottle D: light-weighted mean distance of each pixel's colour shares (r, g, b over their sum) from the piece's own mean share.
  An even tint gives 0, so a glint that turns one colour all over does NOT count here; its tint is given apart.
Ring R: standard deviation, in the zone 3 to 14 px outside the piece, of green less its 2 px blur, over the piece's peak.
MOTTLED: D over 0.20 and at least 0.10 more than without the groups. RINGED: R at least twice as large and over 0.01.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile

I = pathlib.Path('C:/strehl-scratch/impl')
R = {'groups': I / 'qf-javanicafinish/runs/p1/master.tiff', 'fix': I / 'qf-glintsquares/flakes/runs/g4-rank/master.tiff',
     'no groups': I / 'qf-javanicafinish/runs/p1-nohl/master.tiff'}


def mottle(c, m):
    v = np.maximum(c[m], 0)
    s = v.sum(1) + 1e-6
    q = v / s[:, None]
    mean = (q * s[:, None]).sum(0) / s.sum()
    return float((np.linalg.norm(q - mean, axis=1) * s).sum() / s.sum()), (v.sum(0) / v.sum()).tolist()


def ring(c, m):
    k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))      # noqa: E731
    u = m.astype(np.uint8)
    z = (cv2.dilate(u, k(14)) > 0) & (cv2.dilate(u, k(3)) == 0)
    g = c[..., 1]
    return float((g - cv2.GaussianBlur(g, (0, 0), 2))[z].std() / max(c[m].max(), 1e-6))


def selftest():
    y, x = np.mgrid[-24:25, -24:25]
    b = np.exp(-(x * x + y * y) / 18.0)[..., None].astype(np.float32) * np.ones(3, np.float32) * 2
    m = b[..., 0] > .5
    t = b * np.array([1.6, .6, .8], np.float32)
    p = b.copy()
    p[:, :24, 1:] *= .2
    p[:, 24:, :2] *= .3
    w = b + (.1 * np.cos(np.hypot(x, y) * 2.5) * (np.hypot(x, y) > 6))[..., None].astype(np.float32)
    print('plants: white D %.3f R %.4f | even tint D %.3f | red and blue halves D %.3f | rings R %.4f' % (
        mottle(b, m)[0], ring(b, m), mottle(t, m)[0], mottle(p, m)[0], ring(w, m)))


if __name__ == '__main__':
    selftest()
    A = {k: tifffile.memmap(p, mode='r') for k, p in R.items()}
    n = np.concatenate([np.asarray(A['no groups'][i:i + 256]).max(-1) for i in range(0, 6336, 256)])
    k, lab, st, cen = cv2.connectedComponentsWithStats((n > .5).astype(np.uint8), connectivity=8)
    out = []
    for i in range(1, k):
        x, y, w, h, a = st[i]
        if not 6 <= a <= 3000:
            continue
        x0, y0, x1, y1 = max(x - 18, 0), max(y - 18, 0), min(x + w + 18, 9504), min(y + h + 18, 6336)
        m = lab[y0:y1, x0:x1] == i
        g = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        d = dict(x=round(float(cen[i][0])), y=round(float(cen[i][1])), w=int(w), h=int(h), area=int(a))
        for q in A:
            c = np.asarray(A[q][y0:y1, x0:x1], np.float32)
            D, share = mottle(c, g)
            d[q] = dict(D=round(D, 3), R=round(ring(c, m), 4), share=[round(v, 3) for v in share], peak=round(float(c[m].max()), 2),
                        low=round(float(c[g].min()), 3))
        out.append(d)
    json.dump(out, open(sys.argv[1], 'w', newline='\n'), indent=0)
    white = [d for d in out if 1 - min(d['no groups']['share']) / max(d['no groups']['share']) < .35]
    print('pieces', len(out), 'white without the groups', len(white))
    for q in ('groups', 'fix'):
        mo = [d for d in white if d[q]['D'] > .2 and d[q]['D'] - d['no groups']['D'] > .1]
        ri = [d for d in white if d[q]['R'] > .01 and d[q]['R'] > 2 * d['no groups']['R']]
        print(q, 'mottled', len(mo), 'ringed', len(ri), 'both or either', len({(d['x'], d['y']) for d in mo + ri}))
        for d in sorted(mo, key=lambda d: -d[q]['D'] * d['area'] ** .5)[:12]:
            print('  ', d['x'], d['y'], d['area'], 'D', d['no groups']['D'], d['groups']['D'], d['fix']['D'], 'R', d['no groups']['R'], d['groups']['R'], d['fix']['R'])
    print('counting the other way (mottled without, not with):', sum(d['no groups']['D'] > .2 and d['no groups']['D'] - d['groups']['D'] > .1 for d in white))
