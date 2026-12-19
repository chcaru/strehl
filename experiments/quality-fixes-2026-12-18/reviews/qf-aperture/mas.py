"""Review qf-review-aperture, part 2: the finished masters of rig day 12's aperture series, measured by band.

    python -I mas.py select            detail and flat tiles, chosen on r1-f800-on's master alone
    python -I mas.py place <tag> ...   each master placed on r1-f800-on (affine) and its tile spectra kept
    python -I mas.py report <set>      the tables for set `on` or `off` (restoration on or off)
    python -I mas.py restlines         the restoration's own lines from every render log

Masters: C:/strehl-scratch/impl/qf-review-aperture/render/<tag>/master.tiff (linear RGB float32), green channel.
Tags: r1-f800, r1-f710, r1-f560, r2-f800, r2-f710, each `-on` (restoration on, the product's default) and `-off`.

THE SELECTION (fixed here, before any pair was read; on r1-f800-on alone):
- 64 px tiles on a 32 px grid, Hann window, the Hann-weighted level m, band power P_b (bands of 0.05 cycles per
  master px from 0.05 to 0.50, the axis lines left out), the tile's brightest green sample mx;
- a floor per level: the 10th percentile of P(0.10-0.20) / m^2 in 20 log-level bins (the flattest at that level);
- lit: m over the 60th percentile of all tiles' m (the subject, not the dark ground); unclipped: mx under 0.9 of the
  master's 99.99th percentile;
- detail: lit, unclipped, P(0.10-0.20)/m^2 over 30 x the floor at its level, and in the slab: the depth map's frame
  index (if the render wrote one) 3 to 31 of 33 at the tile's centre;
- flat (for noise): lit, unclipped, P(0.10-0.20)/m^2 under 2 x the floor (smooth places on the subject);
- at most 4000 detail and 3000 flat tiles, a fixed random subsample (seed 7), so the stored spectra stay small.

THE MEASURES (per tile and band; C = Re sum F_a conj F_b after the per-tile sub-pixel placement from the phase in
0.02-0.09 cycles/px, then a second from the phase in 0.10-0.20 (as part 1 found necessary); every C and P divided by the tiles' levels, so a brighter picture reads no more detail):
- gn(X : Y | Z) = sum_tiles C(X, Z) / sum_tiles C(Y, Z): X's transfer over Y's, through an independent probe Z.
  Amplitude, noise-free. Fooled UP by any gain on X (a stronger restoration counts as detail; that is what the
  owner sees, so it is read as made and with the restoration off); fooled DOWN by misplacement.
- Same-aperture cross: K_a = sum C(a r1, a r2); sqrt(K_X / K_8) is the amplitude ratio of what both rounds carry
  in common, with no noise in it.
- Temporal noise on flat tiles: N_a = sum (P(a r1) + P(a r2) - 2 C(a r1, a r2)) / 2 (half the power of the rounds'
  difference): like for like, no model. f/5.6 has one round here: its flat-tile power P is given beside f/8's, the
  same tiles (spatial, fooled UP by structure).
- Detail at equal noise: Q = gn^2 x N_8 / N_X (power): a linear filter cannot move it.
- Registration-free detail (power): A_X = sqrt(sum_det (P_X - N_X) / sum_det (P_8 - N_8)), each tile's power over
  its own level squared, N from a noise model fitted on the flat tiles' temporal noise in absolute units, a + c m
  per band (f/8's pair for f/8 and f/5.6, f/7.1's pair for f/7.1). Needs no placement between masters: fooled UP
  by noise left in, by sharpening and by aliasing; it reads the magnitude of detail, not its phase.
"""
import json
import pathlib
import re
import sys

import numpy as np
import scipy.fft as sfft
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-aperture')
RENDER = SCR / 'render'
MAS = SCR / 'mas'
T, STEP = 64, 32
E = [0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
NB = len(E) - 1
REF = 'r1-f800-off'


def hann(n):
    w = 0.5 - 0.5 * np.cos(2 * np.pi * (np.arange(n) + 0.5) / n)
    return np.outer(w, w).astype(np.float32)


WG = hann(T)
_f = sfft.fftfreq(T)
FY, FX = np.meshgrid(_f, _f, indexing='ij')
FR = np.hypot(FY, FX)
AX = (np.abs(FY) < 1e-12) | (np.abs(FX) < 1e-12)
BAND = np.full(FR.shape, -1)
for _b in range(NB):
    BAND[(FR >= E[_b]) & (FR < E[_b + 1]) & ~AX] = _b
BAND = BAND.ravel()
REGB = ((FR >= 0.02) & (FR < 0.09) & ~AX).ravel()
REG2 = ((FR >= 0.10) & (FR < 0.20) & ~AX).ravel()
FYr, FXr = FY.ravel(), FX.ravel()


def green(tag):
    with tifffile.TiffFile(str(RENDER / tag / 'master.tiff')) as tf:
        a = tf.asarray()
    assert a.ndim == 3 and a.shape[2] >= 3, a.shape
    return np.ascontiguousarray(a[:, :, 1], np.float32)


def depth(tag):
    for name in ('result.depth.tif', 'result.depth.tiff', 'depth.tif'):
        p = RENDER / tag / name
        if p.exists():
            return tifffile.imread(str(p))
    return None


def grid(shape):
    ys = np.arange(0, shape[0] - T + 1, STEP)
    xs = np.arange(0, shape[1] - T + 1, STEP)
    yy, xx = np.meshgrid(ys, xs, indexing='ij')
    return yy.ravel(), xx.ravel()


def tile_stack(g, ys, xs):
    return np.stack([g[y:y + T, x:x + T] for y, x in zip(ys, xs)])


def spectra(t):
    m = (t * WG).sum((1, 2)) / WG.sum()
    F = sfft.fft2((t - m[:, None, None]) * WG, workers=8).reshape(len(t), -1)
    return m, F


def bandsum(V):
    out = np.zeros((V.shape[0], NB))
    for b in range(NB):
        out[:, b] = V[:, BAND == b].sum(1)
    return out


def select():
    g = green(REF)
    ys, xs = grid(g.shape)
    P = np.zeros((len(ys), NB))
    m = np.zeros(len(ys))
    mx = np.zeros(len(ys))
    for s0 in range(0, len(ys), 4096):
        t = tile_stack(g, ys[s0:s0 + 4096], xs[s0:s0 + 4096])
        mm, F = spectra(t)
        m[s0:s0 + 4096] = mm
        mx[s0:s0 + 4096] = t.max((1, 2))
        P[s0:s0 + 4096] = bandsum(np.abs(F) ** 2)
    c = (P[:, 2] + P[:, 3]) / np.maximum(m, 1e-9) ** 2
    lv = np.log10(np.maximum(m, 1e-9))
    lit = m > np.percentile(m, 60)
    edges = np.percentile(lv[lit], np.linspace(0, 100, 21))
    idx = np.clip(np.searchsorted(edges, lv, side='right') - 1, 0, 19)
    floor = np.array([np.percentile(c[lit & (idx == k)], 10) if (lit & (idx == k)).sum() > 20 else np.nan
                      for k in range(20)])
    fl = floor[idx]
    white = np.percentile(g, 99.99)
    clean = mx < 0.9 * white
    dm = depth(REF)
    if dm is not None:
        dm = np.asarray(dm)
        if dm.ndim == 3:
            dm = dm[..., 0]
        sy, sx = dm.shape[0] / g.shape[0], dm.shape[1] / g.shape[1]
        dv = dm[np.clip(((ys + T // 2) * sy).astype(int), 0, dm.shape[0] - 1),
                np.clip(((xs + T // 2) * sx).astype(int), 0, dm.shape[1] - 1)].astype(float)
    else:
        dv = None
    det = lit & clean & (c > 30 * fl)
    info = dict(tiles=int(len(ys)), lit=int(lit.sum()), clean=int((lit & clean).sum()), detail_before_depth=int(det.sum()),
                white_p9999=float(white), depth_map=dm is not None)
    if dv is not None:
        info['depth_dtype'] = str(dm.dtype)
        info['depth_p1_p50_p99_on_detail'] = [float(v) for v in np.percentile(dv[det], [1, 50, 99])]
        info['depth_shape'] = list(dm.shape)
    if dv is not None:
        det &= (dv >= 2) & (dv <= 30)       # frame index 0..32: the 3rd to the 31st plane
    flat = lit & clean & (c < 2 * fl)
    # a fixed subsample keeps the stored spectra small: at most 4000 detail and 3000 flat tiles
    rng = np.random.default_rng(7)
    for msk, cap in ((det, 4000), (flat, 3000)):
        on = np.nonzero(msk)[0]
        if len(on) > cap:
            msk[rng.choice(on, len(on) - cap, replace=False)] = False
    info.update(detail=int(det.sum()), flat=int(flat.sum()))
    MAS.mkdir(parents=True, exist_ok=True)
    np.savez(MAS / 'select.npz', ys=ys, xs=xs, det=det, flat=flat, m=m, c=c, fl=fl, dv=dv if dv is not None else np.zeros(0))
    print(info, flush=True)
    return info


def phase_shift(X, sel):
    Xr = X[:, sel]
    w = np.abs(Xr)
    ph = np.angle(Xr)
    fy, fx = FYr[sel], FXr[sel]
    a11, a12, a22 = (w * fy * fy).sum(1), (w * fy * fx).sum(1), (w * fx * fx).sum(1)
    b1, b2 = (w * fy * ph).sum(1), (w * fx * ph).sum(1)
    det = a11 * a22 - a12 * a12
    det = np.where(det == 0, np.inf, det)
    return np.stack([-(a22 * b1 - a12 * b2) / det, -(a11 * b2 - a12 * b1) / det], 1) / (2 * np.pi)


def affine_to_ref(gR, gX):
    """X's coordinates of REF's points: (y, x) -> A @ (1, y, x). Windows of 256 px on a 512 px grid where REF is lit;
    integer peak of a whitened correlation, refined by the phase slope; robust LS (3 passes, 3 MAD)."""
    n = 256
    w = hann(n)
    pts, sh = [], []
    thr = np.percentile(gR, 70)
    for y in range(256, gR.shape[0] - 512, 384):
        for x in range(256, gR.shape[1] - 512, 384):
            a = gR[y:y + n, x:x + n]
            if np.median(a) < thr * 0.3 or a.std() <= 0:
                continue
            best = None
            for it in range(2):
                dy0, dx0 = (0, 0) if best is None else (int(round(best[0])), int(round(best[1])))
                if not (0 <= y + dy0 and y + dy0 + n <= gX.shape[0] and 0 <= x + dx0 and x + dx0 + n <= gX.shape[1]):
                    break
                b = gX[y + dy0:y + dy0 + n, x + dx0:x + dx0 + n]
                FA = sfft.fft2((a - a.mean()) * w)
                FB = sfft.fft2((b - b.mean()) * w)
                Xc = FB * np.conj(FA)
                r = sfft.ifft2(Xc / (np.abs(Xc) + 1e-12)).real
                iy, ix = np.unravel_index(np.argmax(r), r.shape)
                # sub-pixel: a parabola through the peak and its neighbours, each axis
                ym, y0_, yp = r[(iy - 1) % n, ix], r[iy, ix], r[(iy + 1) % n, ix]
                xm, xp = r[iy, (ix - 1) % n], r[iy, (ix + 1) % n]
                fy_ = 0.5 * (ym - yp) / (ym - 2 * y0_ + yp) if (ym - 2 * y0_ + yp) < 0 else 0.0
                fx_ = 0.5 * (xm - xp) / (xm - 2 * y0_ + xp) if (xm - 2 * y0_ + xp) < 0 else 0.0
                dy = (iy if iy < n // 2 else iy - n) + fy_
                dx = (ix if ix < n // 2 else ix - n) + fx_
                best = (dy0 + dy, dx0 + dx, r.max())
            if best is not None and best[2] > 0.05:
                pts.append((y + n / 2, x + n / 2))
                sh.append(best[:2])
    pts, sh = np.array(pts, float), np.array(sh, float)
    A = np.stack([np.ones(len(pts)), pts[:, 0], pts[:, 1]], 1)
    use = np.ones(len(pts), bool)
    for _ in range(3):
        cy = np.linalg.lstsq(A[use], sh[use, 0], rcond=None)[0]
        cx = np.linalg.lstsq(A[use], sh[use, 1], rcond=None)[0]
        res = np.hypot(sh[:, 0] - A @ cy, sh[:, 1] - A @ cx)
        mad = np.median(res[use]) + 1e-6
        use = res < max(3 * 1.4826 * mad, 1.0)
    return cy, cx, dict(windows=int(len(pts)), used=int(use.sum()), resid_rms=float(np.sqrt(np.mean(res[use] ** 2))))


def place(tags):
    sel = dict(np.load(MAS / 'select.npz'))
    keep = sel['det'] | sel['flat']
    ys, xs = sel['ys'][keep], sel['xs'][keep]
    gR = green(REF)
    for tag in tags:
        gX = gR if tag == REF else green(tag)
        if tag == REF:
            cy, cx, info = np.zeros(3), np.zeros(3), dict(windows=0, used=0, resid_rms=0.0)
        else:
            cy, cx, info = affine_to_ref(gR, gX)
        yc, xc = ys + T / 2, xs + T / 2
        dy = cy[0] + cy[1] * yc + cy[2] * xc
        dx = cx[0] + cx[1] * yc + cx[2] * xc
        iy = np.clip(np.round(ys + dy).astype(int), 0, gX.shape[0] - T)
        ix = np.clip(np.round(xs + dx).astype(int), 0, gX.shape[1] - T)
        m = np.zeros(len(ys), np.float32)
        F = np.zeros((len(ys), T * T), np.complex64)
        for s0 in range(0, len(ys), 4096):
            mm, FF = spectra(tile_stack(gX, iy[s0:s0 + 4096], ix[s0:s0 + 4096]))
            m[s0:s0 + 4096] = mm
            F[s0:s0 + 4096] = FF
        np.save(MAS / ('%s-F.npy' % tag), F)
        np.save(MAS / ('%s-m.npy' % tag), m)
        info.update(affine_y=cy.tolist(), affine_x=cx.tolist())
        (MAS / ('%s-place.json' % tag)).write_text(json.dumps(info) + '\n')
        print(tag, info, flush=True)
        del gX, F


def load(tag):
    return np.load(MAS / ('%s-F.npy' % tag), mmap_mode='r'), np.load(MAS / ('%s-m.npy' % tag))


def cross(a, b, idx):
    """Per tile and band: Re sum F_a conj F_b after the sub-pixel placement, over (m_a m_b); and the residual."""
    Fa, ma = load(a)
    Fb, mb = load(b)
    Fa, Fb = np.asarray(Fa[idx]), np.asarray(Fb[idx])
    X = Fa * np.conj(Fb)
    d = phase_shift(X, REGB)
    X = X * np.exp(2j * np.pi * (FYr[None] * d[:, :1] + FXr[None] * d[:, 1:]))
    # second stage, as in part 1 (ran.py refine): the phase in 0.10-0.20, the in-focus detail's own place
    d2 = phase_shift(X, REG2)
    X = X * np.exp(2j * np.pi * (FYr[None] * d2[:, :1] + FXr[None] * d2[:, 1:]))
    d = d + d2
    return bandsum(X.real) / (np.maximum(ma[idx], 1e-9) * np.maximum(mb[idx], 1e-9))[:, None], d


def power(a, idx):
    Fa, ma = load(a)
    Fa = np.asarray(Fa[idx])
    return bandsum(np.abs(Fa) ** 2) / np.maximum(ma[idx], 1e-9)[:, None] ** 2


def blocks(ys, xs):
    return (ys // 512) * 100 + xs // 512


def boot(num, den, blk, boots=400, seed=4):
    ub = np.unique(blk)
    mem = {k: np.nonzero(blk == k)[0] for k in ub}
    rng = np.random.default_rng(seed)
    v = num.sum(0) / den.sum(0)
    bs = []
    for _ in range(boots):
        ix = np.concatenate([mem[k] for k in rng.choice(ub, len(ub))])
        bs.append(num[ix].sum(0) / den[ix].sum(0))
    bs = np.array(bs)
    return v, np.percentile(bs, 5, 0), np.percentile(bs, 95, 0)


def report(which):
    sel = dict(np.load(MAS / 'select.npz'))
    keep = sel['det'] | sel['flat']
    det = sel['det'][keep]
    flat = sel['flat'][keep]
    ys, xs = sel['ys'][keep], sel['xs'][keep]
    di, fi = np.nonzero(det)[0], np.nonzero(flat)[0]
    blk = blocks(ys[di], xs[di])
    t = lambda k: '%s-%s' % (k, which)  # noqa: E731
    out = dict(set=which, detail_tiles=int(len(di)), flat_tiles=int(len(fi)))
    lines = []

    def say(s=''):
        print(s, flush=True)
        lines.append(s)

    hdr = '  %-40s ' % 'band start (cycles per master px)' + ' '.join('%6.2f' % E[b] for b in range(1, NB))
    say('SET %s: detail tiles %d, flat tiles %d' % (which, len(di), len(fi)))
    say('\nCOHERENT GAIN gn(X : Y | Z), ratio of sums over detail tiles (amplitude); second line 5-95 %')
    say(hdr)
    triples = [('f/7.1 r1 : f/8 r1 | f/8 r2', 'r1-f710', 'r1-f800', 'r2-f800'),
               ('f/7.1 r1 : f/8 r1 | f/7.1 r2', 'r1-f710', 'r1-f800', 'r2-f710'),
               ('f/7.1 r2 : f/8 r2 | f/8 r1', 'r2-f710', 'r2-f800', 'r1-f800'),
               ('f/7.1 r2 : f/8 r2 | f/7.1 r1', 'r2-f710', 'r2-f800', 'r1-f710'),
               ('f/5.6 r1 : f/8 r1 | f/8 r2', 'r1-f560', 'r1-f800', 'r2-f800'),
               ('f/5.6 r1 : f/8 r1 | f/7.1 r2', 'r1-f560', 'r1-f800', 'r2-f710'),
               ('null f/8 r2 : f/8 r1 | f/7.1 r1', 'r2-f800', 'r1-f800', 'r1-f710'),
               ('null f/7.1 r2 : f/7.1 r1 | f/8 r1', 'r2-f710', 'r1-f710', 'r1-f800')]
    if which == 'on':
        # f/7.1 restored with f/8's cutoffs (the same restoration design input as f/8): its tag is r1-f710-on8
        triples += [('f/7.1 r1 (f/8 cutoff) : f/8 r1 | f/8 r2', 'r1-f710#8', 'r1-f800', 'r2-f800'),
                    ('f/7.1 r1 (f/8 cutoff) : f/8 r1 | f/7.1 r2', 'r1-f710#8', 'r1-f800', 'r2-f710')]
    out['gn'] = {}
    resid = {}
    tt = t

    def t(k):  # noqa: E306
        return 'r1-f710-on8' if k == 'r1-f710#8' else tt(k)
    for lab, X, Y, Z in triples:
        cx, dxz = cross(t(X), t(Z), di)
        cy, dyz = cross(t(Y), t(Z), di)
        v, lo, hi = boot(cx, cy, blk)
        out['gn'][lab] = dict(r=v[1:].tolist(), lo=lo[1:].tolist(), hi=hi[1:].tolist())
        say('  %-40s ' % lab + ' '.join('%6.3f' % x for x in v[1:]))
        say('  %-40s ' % '' + ' '.join('%6s' % ('%.2f' % (b - a)) for a, b in zip(lo[1:], hi[1:])))
        resid[lab] = [float(np.median(np.abs(dxz))), float(np.median(np.abs(dyz)))]
    say('  (median |sub-pixel placement| applied, X on Z and Y on Z, px: %s)' % '; '.join(
        '%s %.2f %.2f' % (k.split(' |')[0], *v) for k, v in resid.items()))
    say('\nSAME-APERTURE CROSS sqrt(K_X / K_8), detail tiles (amplitude, noise-free)')
    say(hdr)
    K = {}
    for a in ('f800', 'f710'):
        K[a], _ = cross(t('r1-' + a), t('r2-' + a), di)
    v, lo, hi = boot(K['f710'], K['f800'], blk)
    out['cross_same_aperture'] = dict(r=np.sqrt(np.maximum(v[1:], 0)).tolist(), lo=np.sqrt(np.maximum(lo[1:], 0)).tolist(),
                                      hi=np.sqrt(np.maximum(hi[1:], 0)).tolist())
    say('  %-40s ' % 'f/7.1 over f/8' + ' '.join('%6.3f' % x for x in np.sqrt(np.maximum(v[1:], 0))))
    # signal over noise per band (detail tiles): K / N
    say('\nTEMPORAL NOISE on flat tiles, N = (P1 + P2 - 2 C12) / 2 summed; and detail signal K over N (power)')
    say(hdr)
    N = {}
    for a in ('f800', 'f710'):
        P1, P2 = power(t('r1-' + a), fi), power(t('r2-' + a), fi)
        C12, _ = cross(t('r1-' + a), t('r2-' + a), fi)
        N[a] = ((P1 + P2 - 2 * C12) / 2).sum(0)
        out['noise_' + a] = N[a][1:].tolist()
        say('  %-40s ' % ('N f/%s (contrast power, flat tiles)' % a[1:]) + ' '.join('%6.1e' % x for x in N[a][1:]))
        out['signal_over_noise_' + a] = (K[a].sum(0)[1:] / len(di) / (N[a][1:] / len(fi))).tolist()
        say('  %-40s ' % ('K / N per tile f/%s' % a[1:]) + ' '.join('%6.1f' % x for x in out['signal_over_noise_' + a]))
    nr = np.sqrt(N['f710'] / N['f800'])
    out['noise_amp_ratio_710_800'] = nr[1:].tolist()
    say('  %-40s ' % 'noise amplitude f/7.1 over f/8' + ' '.join('%6.3f' % x for x in nr[1:]))
    sp = {k: power(t(k), fi).sum(0) for k in ('r1-f800', 'r1-f710', 'r1-f560', 'r2-f800', 'r2-f710')}
    for k in ('r1-f710', 'r1-f560', 'r2-f800', 'r2-f710'):
        r_ = np.sqrt(sp[k] / sp['r1-f800'])
        out['flat_power_amp_%s_over_r1f800' % k] = r_[1:].tolist()
        say('  %-40s ' % ('flat-tile P (spatial) %s / r1-f800' % k) + ' '.join('%6.3f' % x for x in r_[1:]))
    # registration-free power measure, with a noise model per aperture pair from the flat tiles
    say('\nREGISTRATION-FREE DETAIL (power, debiased by the flat-tile temporal noise model; amplitude = sqrt)')
    say(hdr)
    model = {}
    for a in ('f800', 'f710'):
        _, m1 = load(t('r1-' + a))
        _, m2 = load(t('r2-' + a))
        P1 = power(t('r1-' + a), fi) * m1[fi, None] ** 2
        P2 = power(t('r2-' + a), fi) * m2[fi, None] ** 2
        C12, _ = cross(t('r1-' + a), t('r2-' + a), fi)
        C12 = C12 * (m1[fi] * m2[fi])[:, None]
        Nabs = (P1 + P2 - 2 * C12) / 2
        mm = 0.5 * (m1[fi] + m2[fi])
        A_ = np.stack([np.ones_like(mm), mm], 1)
        model[a] = np.array([np.linalg.lstsq(A_, Nabs[:, b], rcond=None)[0] for b in range(NB)])
    out['noise_model_a_c'] = {a: v.tolist() for a, v in model.items()}

    def detail_power(tag, a):
        _, m = load(t(tag))
        P = power(t(tag), di)
        N = (model[a][None, :, 0] + model[a][None, :, 1] * m[di, None]) / m[di, None] ** 2
        return P - N, N

    D8 = {r: detail_power('r%d-f800' % r, 'f800') for r in (1, 2)}
    out['power'] = {}
    plist = [('f/7.1 r1 / f/8 r1', 'r1-f710', 'f710', 1), ('f/7.1 r2 / f/8 r2', 'r2-f710', 'f710', 2),
             ('f/5.6 r1 / f/8 r1', 'r1-f560', 'f800', 1), ('null f/8 r2 / f/8 r1', 'r2-f800', 'f800', 2),
             ('null f/7.1 r2 / f/7.1 r1', 'r2-f710', 'f710', 'x')]
    if which == 'on':
        plist.append(('f/7.1 r1 (f/8 cutoff) / f/8 r1', 'r1-f710#8', 'f710', 1))
    for lab, tag, a, r in plist:
        Dx, Nx = detail_power(tag, a)
        if r == 'x':
            Dy = detail_power('r1-f710', 'f710')[0]
        else:
            Dy = D8[1] if lab.startswith('null') else D8[r]
            Dy = Dy[0]
        v, lo, hi = boot(Dx, Dy, blk)
        amp = np.sqrt(np.maximum(v, 0))
        out['power'][lab] = dict(r=amp[1:].tolist(), lo=np.sqrt(np.maximum(lo, 0))[1:].tolist(),
                                 hi=np.sqrt(np.maximum(hi, 0))[1:].tolist())
        say('  %-40s ' % lab + ' '.join('%6.3f' % x for x in amp[1:]))
    sn = {r: D8[r][0].sum(0) / D8[r][1].sum(0) for r in (1, 2)}
    say('  %-40s ' % 'f/8 r1 detail power over its noise' + ' '.join('%6.1f' % x for x in sn[1][1:]))
    out['power_snr_f800_r1'] = sn[1][1:].tolist()
    # detail at equal noise
    g71 = np.array(out['gn']['f/7.1 r1 : f/8 r1 | f/8 r2']['r'])
    Q = g71 ** 2 / (N['f710'][1:] / N['f800'][1:])
    out['Q_710_over_800'] = Q.tolist()
    say('  %-40s ' % 'Q = gn^2 x N8 / N7.1 (power)' + ' '.join('%6.3f' % x for x in Q))
    (RES / ('mas-%s.json' % which)).write_text(json.dumps(out, indent=1, default=float) + '\n')
    (RES / ('mas-%s.log' % which)).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def restlines():
    rows = []
    for d in sorted(RENDER.iterdir()):
        lg = d / 'log.txt'
        if not lg.exists():
            continue
        txt = lg.read_text(encoding='utf-8', errors='replace').splitlines()
        keep = [ln for ln in txt if re.search(r'optical restore|cutoff|detail\s+:|system ->|target', ln)][:12]
        rows.append('== %s\n%s' % (d.name, '\n'.join(keep)))
    (RES / 'mas-restoration-lines.txt').write_text('\n'.join(rows) + '\n', encoding='utf-8')
    print('\n'.join(rows))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'select':
        info = select()
        RES.mkdir(exist_ok=True)
        (RES / 'mas-select.json').write_text(json.dumps(info, indent=1) + '\n')
    elif cmd == 'place':
        place(sys.argv[2:])
    elif cmd == 'report':
        report(sys.argv[2])
    elif cmd == 'restlines':
        restlines()
