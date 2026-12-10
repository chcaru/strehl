"""Veil lane: the lens's skirt around in-focus glints, from one plane's full-resolution HDR picture.

  python glints.py <fullres dir> <plane> <out.npz> [--plant A] [--placebo] [--seed N]

Glints are compact local maxima of the HDR green (base where it holds, the short tier scaled by the
measured ratio where the base nears its clip). For each: core energy E_c per colour (sum over r <= 3
px, less the median of the 6-8 px ring), core radius (second moment), neighbours' energy, and ring
statistics (mean and median per colour) out to 112 px. Rings inside 3.5 px read the HDR picture;
rings from 3.5 px read the base exposure alone (the tier's noise is 80 times larger in base units),
with sites that took the tier left out.

--plant A adds synthetic in-focus sources (Gaussian core sigma 1 px, tail A * E / r^3 per px for
r > 2 px, all colours alike) at random body positions before detection: the control for the tail
estimate. --placebo measures the same rings around random body positions that hold no glint, with
energies drawn from the real glints: the kernel must read zero.
"""
import argparse
import json
import pathlib

import numpy as np
from scipy import ndimage as ndi

EDGES = np.array([0, 1.5, 2.5, 3.5, 5, 7, 10, 14, 20, 28, 40, 56, 80, 112])
HALF = 112
MIN_PEAK = 1500.0
CORE_R = 3.0


def ring_index():
    yy, xx = np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1]
    r = np.hypot(yy, xx)
    idx = np.digitize(r, EDGES) - 1
    idx[r >= EDGES[-1]] = -1
    return r, idx


def body_background(g, q=25, block=8, size=9):
    """A robust local level of the body: the q-th percentile of block means over size x size blocks."""
    h, w = g.shape
    b = g[:h // block * block, :w // block * block].reshape(h // block, block, w // block, block).mean((1, 3))
    p = ndi.percentile_filter(b, q, size=size)
    return p, block


def detect(hdr_g, min_peak=MIN_PEAK, ratio=8.0):
    sm = ndi.gaussian_filter(hdr_g, 1.0)
    mx = ndi.maximum_filter(sm, size=9)
    bg, block = body_background(hdr_g)
    ys, xs = np.nonzero((sm == mx) & (sm > min_peak))
    keep = []
    for y, x in zip(ys, xs):
        if y < HALF + 2 or x < HALF + 2 or y >= hdr_g.shape[0] - HALF - 2 or x >= hdr_g.shape[1] - HALF - 2:
            continue
        b = bg[min(y // block, bg.shape[0] - 1), min(x // block, bg.shape[1] - 1)]
        if sm[y, x] > ratio * max(b, 1.0):
            keep.append((y, x, b))
    return keep


def measure(hdr, base, which, points, r, idx, limit=6000, seed=7):
    nring = len(EDGES) - 1
    if len(points) > limit:
        pick = np.random.default_rng(seed).choice(len(points), limit, replace=False)
        points = [points[i] for i in sorted(pick)]
    out = []
    core = np.flatnonzero((r <= CORE_R).ravel())
    ref = np.flatnonzero(((r > 6) & (r <= 8)).ravel())
    five = (r <= 5)
    rings = [np.flatnonzero((idx == k).ravel()) for k in range(nring)]
    yy, xx = np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1]
    for y, x, b in points:
        sl = (slice(y - HALF, y + HALF + 1), slice(x - HALF, x + HALF + 1))
        ph = hdr[(slice(None),) + sl].reshape(3, -1)
        pb = base[(slice(None),) + sl].reshape(3, -1)
        took = (which[sl] > 0).ravel()
        e = [float((ph[c][core] - np.median(ph[c][ref])).sum()) for c in range(3)]
        gcore = (np.clip(ph[1] - np.median(ph[1][ref]), 0, None)).reshape(r.shape) * five
        s = gcore.sum()
        if s <= 0:
            continue
        cy = (gcore * yy).sum() / s
        cx = (gcore * xx).sum() / s
        m2 = float((gcore * ((yy - cy) ** 2 + (xx - cx) ** 2)).sum() / s / 2.0)
        means = np.full((3, nring), np.nan, np.float32)
        meds = np.full((3, nring), np.nan, np.float32)
        for k in range(nring):
            sel = rings[k]
            if EDGES[k + 1] > 3.5:
                src = pb
                sel = sel[~took[sel]]
            else:
                src = ph
            if sel.size < 4:
                continue
            v = src[:, sel]
            means[:, k] = v.mean(1)
            meds[:, k] = np.median(v, axis=1)
        out.append({'y': int(y), 'x': int(x), 'bg': float(b), 'e': e, 'm2': m2, 'means': means, 'meds': meds,
                    'peak': float(ph[1][HALF * (2 * HALF + 1) + HALF]), 'tier_sites': int(took.reshape(r.shape)[five].sum())})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('plane', type=int)
    ap.add_argument('out')
    ap.add_argument('--plant', type=float, default=0.0)
    ap.add_argument('--placebo', action='store_true')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    hdr = np.load(d / ('f%03d-hdr.npy' % a.plane))
    base = np.load(d / ('f%03d-base.npy' % a.plane))
    which = np.load(d / ('f%03d-w.npy' % a.plane))
    r, idx = ring_index()
    rng = np.random.default_rng(a.seed)
    points = detect(hdr[1])
    print('candidates', len(points))
    if a.plant or a.placebo:
        real = measure(hdr, base, which, points[:: max(1, len(points) // 400)], r, idx)
        e_real = np.array([g['e'][1] for g in real if g['m2'] < 2.5 and g['e'][1] > 0])
        bg, block = body_background(hdr[1])
        # random body positions: lit body (bg over 20 DN), no detected glint within 60 px
        occ = np.zeros(hdr[1].shape, bool)
        for y, x, _ in points:
            occ[max(0, y - 60):y + 61, max(0, x - 60):x + 61] = True
        cand = []
        tries = 0
        while len(cand) < 600 and tries < 400000:
            tries += 1
            y = int(rng.integers(HALF + 4, hdr.shape[1] - HALF - 4))
            x = int(rng.integers(HALF + 4, hdr.shape[2] - HALF - 4))
            b = bg[min(y // block, bg.shape[0] - 1), min(x // block, bg.shape[1] - 1)]
            if b > 20 and not occ[y, x]:
                cand.append((y, x, float(b)))
                occ[y - 60:y + 61, x - 60:x + 61] = True
        energies = rng.choice(e_real, len(cand))
        if a.plant:
            core = np.exp(-(r ** 2) / 2.0)
            core /= core.sum()
            tail = np.where(r > 2.0, a.plant / np.maximum(r, 1e-6) ** 3, 0.0)
            for (y, x, b), e in zip(cand, energies):
                sl = (slice(y - HALF, y + HALF + 1), slice(x - HALF, x + HALF + 1))
                for c in range(3):
                    add = e * (core + tail)
                    hdr[(c,) + sl] += add
                    base[(c,) + sl] += add
            got = measure(hdr, base, which, cand, r, idx)
            for g, e in zip(got, energies):
                g['planted_e'] = float(e)
        else:
            got = measure(hdr, base, which, cand, r, idx)
            for g, e in zip(got, energies):
                g['e'] = [float(e)] * 3
                g['m2'] = 1.0
        glints = got
    else:
        glints = measure(hdr, base, which, points, r, idx)
    # neighbours' energy within 40 and 112 px (real detections only)
    ys = np.array([g['y'] for g in glints])
    xs = np.array([g['x'] for g in glints])
    es = np.array([max(g['e'][1], 0.0) for g in glints])
    order = np.argsort(ys)
    n40 = np.zeros(len(glints))
    n112 = np.zeros(len(glints))
    for i in range(len(glints)):
        dsel = np.abs(ys - ys[i]) <= 112
        dd = np.hypot(ys[dsel] - ys[i], xs[dsel] - xs[i])
        ee = es[dsel]
        n40[i] = ee[(dd > 0) & (dd <= 40)].sum()
        n112[i] = ee[(dd > 0) & (dd <= 112)].sum()
    np.savez_compressed(a.out, edges=EDGES, y=ys, x=xs, bg=np.array([g['bg'] for g in glints]),
                        e=np.array([g['e'] for g in glints]), m2=np.array([g['m2'] for g in glints]),
                        peak=np.array([g['peak'] for g in glints]), n40=n40, n112=n112,
                        tier_sites=np.array([g['tier_sites'] for g in glints]),
                        means=np.stack([g['means'] for g in glints]), meds=np.stack([g['meds'] for g in glints]),
                        planted=np.array([g.get('planted_e', np.nan) for g in glints]))
    print('measured', len(glints), 'saved', a.out)


if __name__ == '__main__':
    main()
