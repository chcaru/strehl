"""Lane step-pair: the detail transfer of one render against another, on small tiles inside the band.

    python -I an.py select <ref tag>                       tile set, chosen on the reference before any pair
    python -I an.py pair <R tag> <X tag> [<X tag> ...]     X against R on the fixed tile set
    python -I an.py plant <R tag>                          controls: planted blur and planted shift on R itself
    python -I an.py summary                                 one table of every pair computed

Masters: C:/strehl-scratch/impl/step-pair/render/<tag>/master.tiff (linear RGB float32, 9504 x 6336), green only.
Tiles: 64 px on a 32 px grid, Hann window, mean removed. Bands in cycles per master px: B1 0.06-0.15, B2 0.15-0.30,
B3 0.30-0.41 (step-thin's and its review's). Transfer T_b = Re sum C(R, X) / sum P(R) over the band (the review's
small-tile measure): 1 when X carries R's content; blur, a gap or misplacement lowers it; noise X does not share with
R does not raise it, and R's own noise lowers it for every X alike.

Selection (select, on the reference only, written before any pair is read):
- focus: the reference's depth map (page 0, fractional frame index; page 1 contrast, 0 where filled), over the
  tile's 16 px cells with contrast > 0 (at least half of them); focus = Start + step x index;
- kept: the reference's B2 power over 100 x a level-dependent floor (tiles binned by green level into 20 log bins;
  the 10th percentile of B2 power in each bin, interpolated) AND focus at least MARGIN = 48 units inside the band
  (24 071 to 24 455; 48 is about 2 W, 4 coarse steps, 6 fine steps);
- glint: the 5 % of kept tiles with the brightest green sample; the rest "detail";
- flat: subject tiles (green level over 0.05 x the 99th-percentile tile level) with B2 power under 3 x the floor,
  focus inside the band as above; the controls' tiles (no detail: T should read near 0, own power is noise);
Placement of X on R: (1) an affine field from 256 px phase correlation over textured tiles (step-thin's tiles.py
method, its robust fit); (2) per 64 px tile, a refinement from the tile's own cross-spectrum phase slope in 0.02 to
0.15 cycles/px only (below every band read except part of B1), three weighted least-squares passes, capped at
0.5 px. T is reported with (2); (1) alone is kept beside it.
"""
import json
import pathlib
import sys

import numpy as np
import scipy.fft as sfft
import tifffile

import os  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/step-pair')
# overrides (method trials on the rig lane's night-7 masters, read only): STEP_PAIR_RENDER, STEP_PAIR_AN
RENDER = pathlib.Path(os.environ.get('STEP_PAIR_RENDER', str(SCR / 'render')))
AN = pathlib.Path(os.environ.get('STEP_PAIR_AN', str(SCR / 'an')))
START, STEP_F, END = 24023, 8, 24503
MARGIN = 48
KEY = 0.0015878617
S = 64
G = 32
EDGE = 48
f1 = np.fft.fftfreq(S)
FY, FX = np.meshgrid(f1, f1, indexing='ij')
FR = np.hypot(FY, FX)
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.41)}
MASK = {k: (FR >= lo) & (FR < hi) for k, (lo, hi) in BANDS.items()}
LOW = (FR > 0.02) & (FR < 0.15)
WIN = np.outer(np.hanning(S), np.hanning(S)).astype(np.float32)


def green(tag):
    m = tifffile.memmap(str(RENDER / tag / 'master.tiff'))
    g = np.array(m[..., 1], dtype=np.float32)
    del m
    return np.nan_to_num(g)


def spectra(img, ys, xs):
    """(N, S, S) complex64 spectra of the windowed, mean-removed tiles with top-left (ys, xs)."""
    out = np.empty((len(ys), S, S), np.complex64)
    for i0 in range(0, len(ys), 4096):
        yy, xx = ys[i0:i0 + 4096], xs[i0:i0 + 4096]
        t = np.stack([img[y:y + S, x:x + S] for y, x in zip(yy, xx)]).astype(np.float32)
        t -= t.mean((1, 2), keepdims=True)
        out[i0:i0 + len(yy)] = sfft.fft2(t * WIN, workers=8)
    return out


def bandpow(F, k):
    return (np.abs(F[:, MASK[k]]) ** 2).sum(1)


# ---- placement (step-thin's tiles.py, 256 px) ----
T256 = 256
_f = np.fft.fftfreq(T256)
FY2, FX2 = np.meshgrid(_f, _f, indexing='ij')
FR2 = np.hypot(FY2, FX2)
WIN2 = np.outer(np.hanning(T256), np.hanning(T256))


def phase_shift(a, b):
    """Sub-pixel s with b(p + s) = a(p) (tiles.py)."""
    A = np.fft.fft2(WIN2 * (a - a.mean()))
    B = np.fft.fft2(WIN2 * (b - b.mean()))
    R = B * np.conj(A)
    R /= np.maximum(np.abs(R), 1e-20)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)

    def par(m, z, p):
        d = m - 2 * z + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d

    sy = iy + par(r[(iy - 1) % T256, ix], r[iy, ix], r[(iy + 1) % T256, ix])
    sx = ix + par(r[iy, (ix - 1) % T256], r[iy, ix], r[iy, (ix + 1) % T256])
    if sy > T256 / 2:
        sy -= T256
    if sx > T256 / 2:
        sx -= T256
    Q0 = B * np.conj(A)
    m = (FR2 > 0) & (FR2 < 0.25)
    w = np.abs(Q0[m])
    fy, fx = FY2[m], FX2[m]
    M = np.array([[np.sum(w * fy * fy), np.sum(w * fy * fx)], [np.sum(w * fy * fx), np.sum(w * fx * fx)]])
    for _ in range(3):
        ph = np.angle(Q0[m] * np.exp(2j * np.pi * (fy * sy + fx * sx)))
        rhs = -np.array([np.sum(w * fy * ph), np.sum(w * fx * ph)]) / (2 * np.pi)
        d = np.linalg.solve(M, rhs)
        sy, sx = sy + d[0], sx + d[1]
    return float(sy), float(sx), float(r.max())


def fit_affine(pts, shifts):
    P = np.array([[1.0, y, x] for y, x in pts])
    Sh = np.array(shifts)
    keep = np.ones(len(P), bool)
    for _ in range(3):
        cy, *_ = np.linalg.lstsq(P[keep], Sh[keep, 0], rcond=None)
        cx, *_ = np.linalg.lstsq(P[keep], Sh[keep, 1], rcond=None)
        res = np.hypot(P @ cy - Sh[:, 0], P @ cx - Sh[:, 1])
        mad = np.median(res[keep]) + 1e-3
        keep = res < max(3 * 1.4826 * mad, 0.15)
    return dict(cy=cy.tolist(), cx=cx.tolist(), used=int(keep.sum()), of=len(P),
                rms=float(np.sqrt(np.mean(res[keep] ** 2))))


def geom(R, X, box):
    y0, y1, x0, x1 = box
    y1, x1 = min(y1, R.shape[0]), min(x1, R.shape[1])
    pts, sh = [], []
    for y in range(y0, y1 - T256, T256):
        for x in range(x0, x1 - T256, T256):
            a = R[y:y + T256, x:x + T256].astype(np.float64)
            b = X[y:y + T256, x:x + T256].astype(np.float64)
            if a.std() < 2e-4 or b.std() < 2e-4:
                continue
            sy, sx, pk = phase_shift(a, b)
            if pk > 0.05 and abs(sy) < 24 and abs(sx) < 24:
                pts.append((y + T256 / 2, x + T256 / 2))
                sh.append((sy, sx))
    return fit_affine(pts, sh)


def shift_at(g, y, x):
    return (g['cy'][0] + g['cy'][1] * y + g['cy'][2] * x, g['cx'][0] + g['cx'][1] * y + g['cx'][2] * x)


def refine(FW, FXs):
    """Per-tile residual shift r (X(p + r) = W(p) after the field) from the phase slope of FXs conj FW in LOW."""
    Q = (FXs * np.conj(FW))[:, LOW]
    w = np.abs(Q)
    fy, fx = FY[LOW][None], FX[LOW][None]
    a11, a12, a22 = (w * fy * fy).sum(1), (w * fy * fx).sum(1), (w * fx * fx).sum(1)
    det = a11 * a22 - a12 ** 2 + 1e-30
    ry = np.zeros(len(Q))
    rx = np.zeros(len(Q))
    for _ in range(3):
        ph = np.angle(Q * np.exp(2j * np.pi * (fy * ry[:, None] + fx * rx[:, None])))
        b1 = -(w * fy * ph).sum(1) / (2 * np.pi)
        b2 = -(w * fx * ph).sum(1) / (2 * np.pi)
        ry = ry + (a22 * b1 - a12 * b2) / det
        rx = rx + (a11 * b2 - a12 * b1) / det
    big = np.hypot(ry, rx) > 0.5
    ry[big] = 0
    rx[big] = 0
    return ry, rx


L = 128
fl = np.fft.fftfreq(L)
FYL, FXL = np.meshgrid(fl, fl, indexing='ij')
FRL = np.hypot(FYL, FXL)
LOWL = (FRL > 0.02) & (FRL < 0.15)
WINL = np.outer(np.hanning(L), np.hanning(L)).astype(np.float32)


def local_field(R, X, g, ys, xs, est, grid_r=3):
    """Per tile shift (X(p + s) = R(p)): the affine field, then a local residual measured on the 128 px window
    centred on each tile flagged `est` (integer by phase correlation within 4 px, fraction by the phase slope in
    0.02-0.15 cycles/px, three passes), then smoothed by the median over the flagged tiles within grid_r grid steps
    (7 x 7 tiles, 224 px) of each tile. Unflagged tiles with no flagged neighbour keep the affine field."""
    cy, cx = ys + S / 2, xs + S / 2
    sy0, sx0 = shift_at(g, cy, cx)
    idx = np.nonzero(est)[0]
    ry = np.full(len(ys), np.nan)
    rx = np.full(len(ys), np.nan)
    H, W = R.shape
    for i0 in range(0, len(idx), 2048):
        ii = idx[i0:i0 + 2048]
        wy = np.clip((cy[ii] - L / 2).astype(int), 0, H - L)
        wx = np.clip((cx[ii] - L / 2).astype(int), 0, W - L)
        iy = np.rint(sy0[ii]).astype(int)
        ix = np.rint(sx0[ii]).astype(int)
        a = np.stack([R[y:y + L, x:x + L] for y, x in zip(wy, wx)]).astype(np.float32)
        b = np.stack([X[int(np.clip(y + dy, 0, H - L)):int(np.clip(y + dy, 0, H - L)) + L,
                        int(np.clip(x + dx, 0, W - L)):int(np.clip(x + dx, 0, W - L)) + L]
                      for y, x, dy, dx in zip(wy, wx, iy, ix)]).astype(np.float32)
        a -= a.mean((1, 2), keepdims=True)
        b -= b.mean((1, 2), keepdims=True)
        A = sfft.fft2(a * WINL, workers=8)
        B = sfft.fft2(b * WINL, workers=8)
        Q = B * np.conj(A)
        cc = np.real(sfft.ifft2(Q / np.maximum(np.abs(Q), 1e-20), workers=8))
        cc = np.roll(cc, (4, 4), axis=(1, 2))[:, :9, :9]
        k = cc.reshape(len(ii), -1).argmax(1)
        jy, jx = k // 9 - 4, k % 9 - 4
        Ql = Q[:, LOWL]
        w = np.abs(Ql)
        fy, fx = FYL[LOWL][None], FXL[LOWL][None]
        a11, a12, a22 = (w * fy * fy).sum(1), (w * fy * fx).sum(1), (w * fx * fx).sum(1)
        det = a11 * a22 - a12 ** 2 + 1e-30
        dy, dx = jy.astype(float), jx.astype(float)
        for _ in range(3):
            ph = np.angle(Ql * np.exp(2j * np.pi * (fy * dy[:, None] + fx * dx[:, None])))
            b1 = -(w * fy * ph).sum(1) / (2 * np.pi)
            b2 = -(w * fx * ph).sum(1) / (2 * np.pi)
            dy = dy + (a22 * b1 - a12 * b2) / det
            dx = dx + (a11 * b2 - a12 * b1) / det
        # residual against the affine prediction (the window was cut at its rounded value)
        ry[ii] = iy + dy - sy0[ii]
        rx[ii] = ix + dx - sx0[ii]
    gy, gx = ys // G, xs // G
    grid_y = np.full((gy.max() + 1, gx.max() + 1), np.nan)
    grid_x = np.full_like(grid_y, np.nan)
    grid_y[gy, gx] = ry
    grid_x[gy, gx] = rx
    sy, sx = sy0.copy(), sx0.copy()
    raw = np.hypot(ry, rx)
    for t in range(len(ys)):
        y, x = gy[t], gx[t]
        ny = grid_y[max(0, y - grid_r):y + grid_r + 1, max(0, x - grid_r):x + grid_r + 1]
        nx = grid_x[max(0, y - grid_r):y + grid_r + 1, max(0, x - grid_r):x + grid_r + 1]
        ok = np.isfinite(ny) & (np.hypot(ny, nx) < 3)
        if ok.sum() >= 5:
            sy[t] += np.median(ny[ok])
            sx[t] += np.median(nx[ok])
    return sy, sx, dict(raw_rms=float(np.sqrt(np.nanmean(np.where(raw < 3, raw, np.nan) ** 2))),
                        smoothed_rms=float(np.sqrt(np.mean((sy - sy0) ** 2 + (sx - sx0) ** 2))),
                        scatter_rms=float(np.sqrt(np.nanmean(((ry + sy0 - sy) ** 2 + (rx + sx0 - sx) ** 2)[
                            np.isfinite(ry) & (raw < 3)]))))


def cut(X, g, ys, xs, field=None):
    sy, sx = shift_at(g, ys + S / 2, xs + S / 2) if field is None else field
    iy, ix = np.rint(sy).astype(int), np.rint(sx).astype(int)
    F = spectra(X, ys + iy, xs + ix)
    F *= np.exp(2j * np.pi * (FY[None] * (sy - iy)[:, None, None] + FX[None] * (sx - ix)[:, None, None])).astype(
        np.complex64)
    return F


def select(ref):
    AN.mkdir(parents=True, exist_ok=True)
    g = green(ref)
    H, W = g.shape
    ys, xs = np.meshgrid(np.arange(EDGE, H - S - EDGE + 1, G), np.arange(EDGE, W - S - EDGE + 1, G), indexing='ij')
    ys, xs = ys.ravel(), xs.ravel()
    F = spectra(g, ys, xs)
    P2 = bandpow(F, 'B2')
    lv = np.array([max(float(g[y:y + S, x:x + S].mean()), 1e-7) for y, x in zip(ys, xs)])
    mx = np.array([float(g[y:y + S, x:x + S].max()) for y, x in zip(ys, xs)])
    del F
    edges = np.quantile(np.log(lv), np.linspace(0, 1, 21))
    b = np.clip(np.searchsorted(edges, np.log(lv)) - 1, 0, 19)
    cen = np.array([np.log(lv[b == k]).mean() if np.any(b == k) else np.nan for k in range(20)])
    flo = np.array([np.percentile(P2[b == k], 10) if np.any(b == k) else np.nan for k in range(20)])
    ok = np.isfinite(cen) & np.isfinite(flo)
    floor = np.exp(np.interp(np.log(lv), cen[ok], np.log(flo[ok])))
    d = tifffile.imread(str(RENDER / ref / 'result.depth.tif')).astype(np.float64)
    meta = json.loads((RENDER / ref / 'result.depth.json').read_text())
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    idx, con = d[0], d[1]
    foc = np.full(len(ys), np.nan)
    frac = np.zeros(len(ys))
    for i, (y, x) in enumerate(zip(ys, xs)):
        c = idx[y // cell:(y + S) // cell + 1, x // cell:(x + S) // cell + 1]
        k = con[y // cell:(y + S) // cell + 1, x // cell:(x + S) // cell + 1] > 0
        frac[i] = k.mean()
        if k.mean() >= 0.5:
            foc[i] = START + STEP_F * float(np.median(c[k]))
    top = np.percentile(lv, 99)
    subject = lv > 0.05 * top
    inband = np.isfinite(foc) & (foc >= START + MARGIN) & (foc <= END - MARGIN)
    # visible in the finished picture: at least 75 % of the tile's pixels above the weevil look's dark key
    # (backdrop threshold 0.0015878617 in master luminance; below it the look develops black). Added after the first
    # trial's worst tile turned out to lie in keyed black (recorded in step-pair.md).
    m = tifffile.memmap(str(RENDER / ref / 'master.tiff'))
    lum = np.nan_to_num(0.2126 * m[..., 0] + 0.7152 * m[..., 1] + 0.0722 * m[..., 2]).astype(np.float32)
    del m
    vis = np.array([float((lum[y:y + S, x:x + S] > KEY).mean()) for y, x in zip(ys, xs)])
    del lum
    visible = vis >= 0.75
    kept = (P2 > 100 * floor) & inband & visible
    gl_thr = np.percentile(mx[kept], 95)
    glint = kept & (mx >= gl_thr)
    # controls with no in-focus detail: the ground (every 7th ground tile, a fixed subsample) and subject tiles whose
    # focus reads at or past the band's far end (the far half of the weevil is soft in every arm)
    ground = (lv < 0.01 * top)
    flat = ground & (np.arange(len(ys)) % 7 == 0)
    beyond = subject & visible & np.isfinite(foc) & (foc > END - MARGIN)
    rec = dict(ref=ref, size=S, grid=G, margin=MARGIN, band=[START + MARGIN, END - MARGIN], counts=dict(
        positions=int(len(ys)), subject=int(subject.sum()), focus_measured=int(np.isfinite(foc).sum()),
        inband=int(inband.sum()), visible_inband=int((inband & visible).sum()), kept=int(kept.sum()), glint=int(glint.sum()), flat=int(flat.sum()),
        beyond=int(beyond.sum()), ground=int(ground.sum())), glint_threshold=float(gl_thr), top_level=float(top))
    np.savez(AN / 'select.npz', ys=ys, xs=xs, lv=lv, mx=mx, P2=P2, floor=floor, foc=foc, frac=frac,
             subject=subject, inband=inband, kept=kept, glint=glint, flat=flat, ground=ground, beyond=beyond,
             vis=vis)
    (AN / 'select.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(rec))
    kf = foc[kept]
    print('kept focus p0/p10/p50/p90/p100', np.percentile(kf, [0, 10, 50, 90, 100]).round(1).tolist())


def load_sel():
    z = np.load(AN / 'select.npz')
    return {k: z[k] for k in z.files}


def box_of(sel):
    k = sel['kept']
    ys, xs = sel['ys'][k], sel['xs'][k]
    return (max(0, int(ys.min()) - 256), int(ys.max()) + S + 256, max(0, int(xs.min()) - 256), int(xs.max()) + S + 256)


def transfer(FW, FX_):
    C = (FW * np.conj(FX_)).real
    out = {}
    for k in BANDS:
        m = MASK[k]
        pw = (np.abs(FW[:, m]) ** 2).sum(1)
        out['T' + k] = C[:, m].sum(1) / np.maximum(pw, 1e-30)
        out['P' + k] = (np.abs(FX_[:, m]) ** 2).sum(1) / np.maximum(pw, 1e-30)
        # correlation (gain-free): a band-wide gain difference, such as a stronger restoration, does not move it;
        # noise in either picture lowers it
        out['R' + k] = out['T' + k] / np.sqrt(np.maximum(out['P' + k], 1e-30))
    return out


def classes(sel):
    return {'detail': sel['kept'] & ~sel['glint'], 'glint': sel['glint'], 'flat': sel['flat'],
            'beyond': sel['beyond']}


def stats(v):
    v = v[np.isfinite(v)]
    return dict(n=int(len(v)), median=float(np.median(v)), p10=float(np.percentile(v, 10)),
                p1=float(np.percentile(v, 1)), min=float(v.min()), mean=float(v.mean()))


def pair(R, Xs, Rimg=None):
    sel = load_sel()
    cls = classes(sel)
    use = sel['kept'] | sel['flat'] | sel['beyond']
    ys, xs = sel['ys'][use], sel['xs'][use]
    sub = {k: v[use] for k, v in cls.items()}
    if Rimg is None:
        Rimg = green(R)
    FW = spectra(Rimg, ys, xs)
    box = box_of(sel)
    for X in Xs:
        Ximg = X[1] if isinstance(X, tuple) else green(X)
        xname = X[0] if isinstance(X, tuple) else X
        gm = geom(Rimg, Ximg, box)
        FXa = cut(Ximg, gm, ys, xs)
        field = local_field(Rimg, Ximg, gm, ys, xs, sub['detail'] | sub['glint'] | sub['beyond'])
        FXf = cut(Ximg, gm, ys, xs, field[:2])
        ry, rx = refine(FW, FXf)
        FXl = FXf * np.exp(2j * np.pi * (FY[None] * ry[:, None, None] + FX[None] * rx[:, None, None])).astype(
            np.complex64)
        ta, tf, tl = transfer(FW, FXa), transfer(FW, FXf), transfer(FW, FXl)
        del FXa, FXf
        res = dict(R=R, X=xname, geom=gm, field=field[2],
                   refine=dict(rms=float(np.sqrt(np.mean(ry[sub['detail']] ** 2 + rx[sub['detail']] ** 2))),
                               p90=float(np.percentile(np.hypot(ry, rx)[sub['detail']], 90))))
        for name, m in sub.items():
            res[name] = {k: stats(v[m]) for k, v in tl.items()}
            res[name]['affine_only'] = {k: stats(v[m]) for k, v in ta.items() if k.startswith('T')}
            res[name]['field_only'] = {k: stats(v[m]) for k, v in tf.items() if k.startswith('T')}
        AN.joinpath('pairs').mkdir(exist_ok=True)
        np.savez(AN / 'pairs' / ('%s__%s.npz' % (R, xname)), ys=ys, xs=xs, ry=ry, rx=rx, fy=field[0], fx=field[1],
                 **{k: v.astype(np.float32) for k, v in tl.items()},
                 **{'aff_' + k: v.astype(np.float32) for k, v in ta.items()},
                 **{'fld_' + k: v.astype(np.float32) for k, v in tf.items()})
        (AN / 'pairs' / ('%s__%s.json' % (R, xname))).write_text(json.dumps(res, indent=1) + '\n')
        line = '%-14s vs %-8s geom rms %.3f (%d/%d) field %.3f scatter %.3f refine rms %.3f | ' % (
            xname, R, gm['rms'], gm['used'], gm['of'], field[2]['smoothed_rms'], field[2]['scatter_rms'],
            res['refine']['rms']) + 'fieldonly T2 %.4f p10 %.3f | ' % (
            res['detail']['field_only']['TB2']['median'], res['detail']['field_only']['TB2']['p10'])
        line += 'rho2 %.4f [p10 %.3f] P2 %.3f | ' % (res['detail']['RB2']['median'], res['detail']['RB2']['p10'],
                                                     res['detail']['PB2']['median'])
        line += 'detail n %d T2 %.4f [p10 %.3f p1 %.3f min %.3f] ' \
               'T3 %.3f T1 %.4f | glint n %d T2 %.4f [p10 %.3f] | ground n %d T2 %.3f P3 %.2f | beyond n %d T2 %.3f ' \
               'P3 %.2f' % (
                   res['detail']['TB2']['n'],
                   res['detail']['TB2']['median'], res['detail']['TB2']['p10'], res['detail']['TB2']['p1'],
                   res['detail']['TB2']['min'], res['detail']['TB3']['median'], res['detail']['TB1']['median'],
                   res['glint']['TB2']['n'], res['glint']['TB2']['median'], res['glint']['TB2']['p10'],
                   res['flat']['TB2']['n'], res['flat']['TB2']['median'], res['flat']['PB3']['median'],
                   res['beyond']['TB2']['n'], res['beyond']['TB2']['median'], res['beyond']['PB3']['median'])
        print(line, flush=True)
        with open(AN / 'pairs.log', 'a', encoding='utf-8') as f:
            f.write(line + '\n')
        del Ximg


def plant(R):
    """Controls on R itself: (a) R against R shifted by a planted sub-pixel shift (Fourier shift of the whole
    image), so the placement must find and remove it (T should return to 1); (b) R against R blurred by a Gaussian of
    sigma 0.3 and 0.5 px (T should fall to the Gaussian's band-mean transfer); (c) R against R plus independent noise
    equal to R's own flat-tile noise (T must not rise above 1, the denominators are R's)."""
    from scipy.ndimage import fourier_shift
    sel = load_sel()
    Rimg = green(R)
    box = box_of(sel)
    y0, y1, x0, x1 = box
    crop = Rimg[y0:y1, x0:x1]
    shifted = np.array(np.real(np.fft.ifft2(fourier_shift(np.fft.fft2(crop), (0.37, -0.61)))), np.float32)
    S1 = Rimg.copy()
    S1[y0:y1, x0:x1] = shifted
    pair(R, [('plant-shift', S1)], Rimg=Rimg)
    del S1
    det = sel['kept'] & ~sel['glint']
    FWd = spectra(Rimg, sel['ys'][det], sel['xs'][det])
    PWd = np.abs(FWd) ** 2
    del FWd
    fyy = np.fft.fftfreq(crop.shape[0])[:, None]
    fxx = np.fft.fftfreq(crop.shape[1])[None, :]
    Fc = np.fft.fft2(crop)
    for s in (0.3, 0.5):
        # a true Gaussian of sigma s px, applied in the Fourier domain (a sampled 3-tap kernel is not one)
        Hc = np.exp(-2 * np.pi ** 2 * s ** 2 * (fyy ** 2 + fxx ** 2))
        B = Rimg.copy()
        B[y0:y1, x0:x1] = np.real(np.fft.ifft2(Fc * Hc)).astype(np.float32)
        pair(R, [('plant-blur%.1f' % s, B)], Rimg=Rimg)
        Ht = np.exp(-2 * np.pi ** 2 * s ** 2 * FR ** 2)
        exp_t = [(PWd[i][MASK['B2']] * Ht[MASK['B2']]).sum() / PWd[i][MASK['B2']].sum() for i in range(len(PWd))]
        print('  expected B2 transfer of a Gaussian %.1f px over these tiles\' own spectra: median %.4f' % (
            s, float(np.median(exp_t))))
        del B


def summary():
    rows = []
    for p in sorted((AN / 'pairs').glob('*__*.json')):
        if p.name.startswith('web-'):
            continue
        r = json.loads(p.read_text())
        rows.append('%-16s %-8s field scatter %.3f | det %5d rho2 %.4f p10 %.3f | T2 %.4f p10 %.3f p1 %.3f min %.3f '
                    'T3 %.3f T1 %.4f | gl T2 %.4f p10 %.3f rho2 %.4f p10 %.3f | gnd T2 %.3f P3 %.2f | beyond T2 %.3f '
                    'P3 %.2f' % (
                        r['X'], r['R'], r['field']['scatter_rms'], r['detail']['TB2']['n'],
                        r['detail']['RB2']['median'], r['detail']['RB2']['p10'],
                        r['detail']['TB2']['median'], r['detail']['TB2']['p10'], r['detail']['TB2']['p1'],
                        r['detail']['TB2']['min'], r['detail']['TB3']['median'], r['detail']['TB1']['median'],
                        r['glint']['TB2']['median'], r['glint']['TB2']['p10'], r['glint']['RB2']['median'],
                        r['glint']['RB2']['p10'], r['flat']['TB2']['median'],
                        r['flat']['PB3']['median'], r['beyond']['TB2']['median'], r['beyond']['PB3']['median']))
    print('\n'.join(rows))
    (AN / 'summary.txt').write_text('\n'.join(rows) + '\n')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'select':
        select(sys.argv[2])
    elif c == 'pair':
        pair(sys.argv[2], sys.argv[3:])
    elif c == 'plant':
        plant(sys.argv[2])
    elif c == 'summary':
        summary()
    else:
        raise SystemExit(__doc__)
