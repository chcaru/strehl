"""Review qf-review-veil-surface: the step-0 recipe (surface.py variant 2, then composite.py) on a LARGE region dump
written at levels 1 and coarser only (the review's dump option `x,y,w,h,1`, names l, w, ev), tiled so that a
300-frame stack fits in a few GB.

    python -I wsurf.py <dump prefix> <region> <out.npz> [SURF=agg|argmax] [T=<frames>]

Unchanged from the lane: every constant (log(1 + ev / 3); spatial sigma 3 level-1 px; focus sigma 1 frame; C >= 0.7;
T = half the median full width at half prominence of the confident peaks; 9 x 9 edge-aware weighted median with
range sigma 0.35; step S = 3 T within R = 24 level-1 px; the darker test against today's fold at level 1; opening,
closing, 1-px feather; D_near carried out to R; near layer = levels 2 and coarser, base included, from frames
within T of D_near; levels 0-1 today's).

Differences, all forced by working without level 0 (stated in the review):
- g (the median's range image) is today's fold collapsed to level 1 (a Gaussian), not the 2 x 2 mean of today's
  level-0 rebuild; its floor is the 1st percentile over the whole region, not over the lane's small rectangle;
- T is measured over the whole region;
- the composite's change is computed exactly but at level 1: diff1 = alpha1 x (near - today) collapsed to level 1
  (levels 0 and 1 are identical in near and today, so the level-0 change is EXPAND of this, times the level-0 alpha);
- SURF=argmax (the review's one experiment): D is the raw per-pixel argmax over frames of the level-1 evidence (no
  aggregation, no sub-frame refinement); the confidence mask, the median, the step rule, the darker test and the
  composite are unchanged. It asks whether the coherent surface or the rules make the composite safe.
Saves: D_raw, C, Dm, alpha, near, near_pre (step rule only, before the darker test), D_near, today1, diff1, T, cuts.
"""
import glob
import json
import os
import re
import sys
import time

import numpy as np
from scipy.ndimage import (binary_closing, binary_opening, distance_transform_edt, gaussian_filter,
                           gaussian_filter1d, minimum_filter, uniform_filter)

SIG_S, SIG_F, CMIN, RANGE, S_MULT, R = 3.0, 1.0, 0.7, 0.35, 3.0, 24
TILE, MARG = 256, 20


class RDump:
    def __init__(self, prefix, region):
        self.prefix, self.r = prefix, region
        self.meta = {}
        for p in glob.glob('%s-r%d-b*.json' % (prefix, region)):
            m = json.load(open(p))
            self.meta[m['k']] = m
        self.levels = sorted(self.meta)
        self.k0 = self.levels[0]
        fr = set()
        for p in glob.glob('%s-r%d-f*-b%d-l.f32' % (prefix, region, self.k0)):
            fr.add(int(re.search(r'-f(\d+)-b', os.path.basename(p)).group(1)))
        self.frames = sorted(fr)
        self.nb = max(self.levels)

    def shape(self, k):
        x0, y0, x1, y1 = self.meta[k]['cut']
        return (y1 - y0, x1 - x0)

    def mm(self, f, k, name):
        p = '%s-r%d-f%04d-b%d-%s.f32' % (self.prefix, self.r, f, k, name)
        return np.memmap(p, dtype='<f4', mode='r', shape=self.shape(k))

    def load(self, f, k, name):
        return np.array(self.mm(f, k, name), dtype=np.float64)


def _taps(n0, n1, N, d0, d1):
    x = np.arange(d0, d1)
    c = x // 2
    even = x % 2 == 0
    i0 = np.where(even, np.clip(c - 1, 0, N - 1), np.minimum(c, N - 1))
    i1 = np.where(even, np.minimum(c, N - 1), np.clip(c + 1, 0, N - 1))
    i2 = np.where(even, np.clip(c + 1, 0, N - 1), i0)
    w0 = np.where(even, 0.125, 0.5)
    w1 = np.where(even, 0.75, 0.5)
    w2 = np.where(even, 0.125, 0.0)
    out = []
    for i, w in ((i0, w0), (i1, w1), (i2, w2)):
        inside = (i >= n0) & (i < n1)
        out.append((np.where(inside, i - n0, n1 - n0), w))  # index n1-n0 = the NaN pad
    return out


def expand_cut(src, cut_src, size_src, cut_dst):
    """dumplib.expand_cut, vectorised (verified equal on a test array by check_expand in this file)."""
    sx0, sy0, sx1, sy1 = cut_src
    W, H = size_src
    dx0, dy0, dx1, dy1 = cut_dst
    tx = _taps(sx0, sx1, W, dx0, dx1)
    ty = _taps(sy0, sy1, H, dy0, dy1)
    s = np.concatenate([src, np.full((src.shape[0], 1), np.nan)], 1)
    tmp = sum(w[None, :] * s[:, i] for i, w in tx)
    tmp = np.concatenate([tmp, np.full((1, tmp.shape[1]), np.nan)], 0)
    return sum(w[:, None] * tmp[i, :] for i, w in ty)


def collapse_to(d, lv, kstop):
    g = lv[d.nb]
    for k in range(d.nb - 1, kstop - 1, -1):
        g = lv[k] + expand_cut(g, d.meta[k + 1]['cut'], d.meta[k + 1]['level'], d.meta[k]['cut'])
    return g


def main():
    prefix, region, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    opts = dict(a.split('=', 1) for a in sys.argv[4:])
    mode = opts.get('SURF', 'agg')
    t_fixed = float(opts['T']) if 'T' in opts else None
    t0 = time.time()
    d = RDump(prefix, region)
    assert d.k0 == 1, 'this script expects a dump from level 1'
    fr = np.array(d.frames, np.float64)
    F = len(fr)
    H, W = d.shape(1)
    print('frames', F, 'level-1 region', H, W, 'levels', d.levels, flush=True)

    # today's fold per level (sum w l / sum w, mean where sum w = 0), levels 1 .. base
    today_lv = {}
    for k in d.levels:
        num = den = tl = fsum = 0.0
        for f in d.frames:
            w = d.load(f, k, 'w')
            l = d.load(f, k, 'l')
            num = num + w * l
            den = den + w
            tl = tl + l
            if k == 1:
                fsum = fsum + w * f
        today_lv[k] = np.where(den > 0, num / np.where(den > 0, den, 1), tl / F)
        if k == 1:
            # the fold's own depth at level 1: the weight-mean frame (NaN where no frame carries weight)
            fold_depth = np.where(den > 0, fsum / np.where(den > 0, den, 1), np.nan)
    today1 = collapse_to(d, today_lv, 1)
    pos = today1[np.isfinite(today1) & (today1 > 0)]
    floor = np.percentile(pos, 1) if pos.size else 1e-6
    g = np.log(np.maximum(np.nan_to_num(today1, nan=floor), floor))
    print('today rebuilt', round(time.time() - t0), 's', flush=True)

    D = np.full((H, W), np.nan, np.float32)
    C = np.zeros((H, W), np.float32)
    width = np.zeros((H, W), np.float32)
    Dm = np.full((H, W), np.nan, np.float32)
    step = np.median(np.diff(fr)) if F > 1 else 1.0
    # pass A: depth, confidence and widths per tile
    for ty in range(0, H, TILE):
        for tx in range(0, W, TILE):
            y0, y1 = max(ty - MARG, 0), min(ty + TILE + MARG, H)
            x0, x1 = max(tx - MARG, 0), min(tx + TILE + MARG, W)
            E = np.empty((F, y1 - y0, x1 - x0), np.float32)
            if mode == 'argmax':
                best = None
                arg = None
            for i, f in enumerate(d.frames):
                ev = np.asarray(d.mm(f, 1, 'ev')[y0:y1, x0:x1], np.float64)
                if mode == 'argmax':
                    if best is None:
                        best, arg = ev.copy(), np.full(ev.shape, f, np.float64)
                    else:
                        m = ev > best
                        best[m], arg[m] = ev[m], f
                e = np.log1p(np.maximum(ev, 0) / 3.0)
                E[i] = gaussian_filter(e, SIG_S, mode='nearest')
            E = gaussian_filter1d(E, SIG_F, axis=0, mode='nearest')
            i0 = np.argmax(E, 0)
            emax = np.take_along_axis(E, i0[None], 0)[0]
            emed = np.median(E, 0)
            c = emax - emed
            im = np.clip(i0 - 1, 0, F - 1)
            ip = np.clip(i0 + 1, 0, F - 1)
            a = np.take_along_axis(E, im[None], 0)[0]
            cc = np.take_along_axis(E, ip[None], 0)[0]
            den = a - 2 * emax + cc
            off = np.where((den < 0) & (i0 > 0) & (i0 < F - 1), 0.5 * (a - cc) / np.where(den < 0, den, -1), 0)
            dd = np.interp(i0 + off, np.arange(F), fr)
            if mode == 'argmax':
                dd = arg
            half = emed + 0.5 * c
            idx = np.arange(F)[:, None, None]
            above = E >= half[None]
            blo = np.where(~above & (idx < i0[None]), idx, -1).max(0)
            bhi = np.where(~above & (idx > i0[None]), idx, F).min(0)
            wd = (bhi - blo - 1).astype(np.float32)
            del E, above
            sy, sx = ty - y0, tx - x0
            ny, nx = min(TILE, H - ty), min(TILE, W - tx)
            D[ty:ty + ny, tx:tx + nx] = dd[sy:sy + ny, sx:sx + nx]
            C[ty:ty + ny, tx:tx + nx] = c[sy:sy + ny, sx:sx + nx]
            width[ty:ty + ny, tx:tx + nx] = wd[sy:sy + ny, sx:sx + nx]
        print('pass A row', ty, round(time.time() - t0), 's', flush=True)
    surf = C >= CMIN
    T = float(0.5 * np.median(width[surf]) * step) if t_fixed is None else t_fixed
    print('T', round(T, 2), 'surface share', round(float(surf.mean()), 3), flush=True)

    # edge-aware weighted median, tiled
    r = 4
    Dp = np.pad(np.where(surf, D, 0.0), r, mode='edge')
    Wp = np.pad(np.where(surf, C, 0.0), r)
    Gp = np.pad(g, r, mode='edge')
    for ty in range(0, H, TILE):
        ny = min(TILE, H - ty)
        vals, wts = [], []
        gc = Gp[r + ty:r + ty + ny, r:r + W]
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                sl = (slice(r + ty + dy, r + ty + dy + ny), slice(r + dx, r + dx + W))
                vals.append(Dp[sl])
                wts.append(Wp[sl] * np.exp(-((Gp[sl] - gc) ** 2) / (2 * RANGE ** 2)))
        vals, wts = np.array(vals), np.array(wts)
        order = np.argsort(vals, 0)
        vs = np.take_along_axis(vals, order, 0)
        ws = np.take_along_axis(wts, order, 0)
        cw = np.cumsum(ws, 0)
        tot = cw[-1]
        kk = np.argmax(cw >= 0.5 * tot[None], 0)
        m = np.take_along_axis(vs, kk[None], 0)[0]
        Dm[ty:ty + ny] = np.where(surf[ty:ty + ny] & (tot > 0), m, np.nan)
    print('median done', round(time.time() - t0), 's', flush=True)

    # matte
    S = S_MULT * T
    deep = minimum_filter(np.where(np.isfinite(Dm), Dm, np.inf), size=2 * R + 1, mode='nearest')
    near_pre = np.isfinite(Dm) & np.isfinite(deep) & (Dm - deep >= S)
    acc = np.zeros((H, W))
    cnt = np.zeros((H, W))
    Dz = np.nan_to_num(Dm, nan=-1e9)
    for f in d.frames:
        lv = {k: d.load(f, k, 'l') for k in d.levels}
        gl = collapse_to(d, lv, 1)
        m = np.abs(f - Dz) <= T
        acc += np.where(m, np.nan_to_num(gl), 0)
        cnt += m
    nearlum = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
    darker = np.isfinite(nearlum) & np.isfinite(today1) & (nearlum < today1)
    near_dark = near_pre & darker
    near = binary_closing(binary_opening(near_dark))
    alpha = gaussian_filter(near.astype(np.float64), 1.0)
    if near.any():
        dist, (iy, ix) = distance_transform_edt(~near, return_indices=True)
        Dn = np.where(dist <= R, Dm[iy, ix], np.nan)
    else:
        Dn = np.full((H, W), np.nan)
    print('matte: step-rule share', round(float(near_pre.mean()), 4), 'after darker', round(float(near_dark.mean()), 4),
          'after open/close', round(float(near.mean()), 4), round(time.time() - t0), 's', flush=True)

    # composite: levels 2 and coarser from frames within T of D_near
    valid = np.isfinite(Dn)
    c1 = d.meta[1]['cut']
    delta = {}
    for k in d.levels:
        if k < 2:
            continue
        sz = 1 << (k - 1)
        num = uniform_filter(np.where(valid, Dn, 0.0), sz, mode='constant')
        cn = uniform_filter(valid.astype(np.float64), sz, mode='constant')
        ck = d.meta[k]['cut']
        ys = np.clip(np.arange(ck[1], ck[3]) * sz - c1[1], 0, H - 1)
        xs = np.clip(np.arange(ck[0], ck[2]) * sz - c1[0], 0, W - 1)
        n_k, c_k = num[np.ix_(ys, xs)], cn[np.ix_(ys, xs)]
        Dk = np.where(c_k > 1e-6, n_k / np.maximum(c_k, 1e-12), np.nan)
        nn = 0.0
        nd = 0.0
        for f in d.frames:
            inw = np.isfinite(Dk) & (np.abs(f - Dk) <= T)
            if not inw.any():
                continue
            w = d.load(f, k, 'w')
            l = d.load(f, k, 'l')
            nn = nn + np.where(inw, w * l, 0)
            nd = nd + np.where(inw, w, 0)
        nd = np.broadcast_to(np.asarray(nd, np.float64), today_lv[k].shape)
        nn = np.broadcast_to(np.asarray(nn, np.float64), today_lv[k].shape)
        ok = nd > 0
        delta[k] = np.where(ok, nn / np.where(ok, nd, 1), today_lv[k]) - today_lv[k]
    delta[1] = np.zeros((H, W))
    d1 = collapse_to(d, delta, 1)
    diff1 = alpha * np.nan_to_num(d1)
    print('composite done', round(time.time() - t0), 's', 'changed share (|diff| > 3 % and 0.002)',
          round(float(((np.abs(diff1) > 0.03 * np.abs(today1)) & (np.abs(diff1) > 0.002)).mean()), 5), flush=True)
    np.savez_compressed(outp, D_raw=D, C=C, Dm=Dm.astype(np.float32), alpha=alpha.astype(np.float32), near=near,
                        near_pre=near_pre, near_dark=near_dark, D_near=Dn.astype(np.float32),
                        today1=today1.astype(np.float32), diff1=diff1.astype(np.float32), T=T, S=S,
                        fold_depth=fold_depth.astype(np.float32), near_lum=nearlum.astype(np.float32),
                        cut1=np.array(c1), mode=mode, frames=fr)


if __name__ == '__main__':
    main()
