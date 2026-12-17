"""Review of lane c4-pair: the lane's coherent gain checked for exposure, registration and estimator.

    python -I rv.py levelg                 level-normalised gain and registration-free amplitude ratios, every set
    python -I rv.py plants                 planted level, blur, shift, local warps and scale on rigG1, through probes
    python -I rv.py subreg                 within-tile misregistration (32 px quadrants) of the real pairs and plants
    python -I rv.py mine                   g(G2 : G1 | G3) by this review's own registration and spectra

Reads (read only): the lane's masters C:/strehl-scratch/impl/c4-pair/render/<tag>/master.tiff, its selection
an/select.npz and its pairs an/pairs/<Z>__<X>.npz (lane scripts an.py and c4an.py, copied unchanged beside this
file, are imported only for their tile, spectra and placement functions; nothing is written in the lane's
scratch). Writes small JSON to ../results and planted pairs to C:/strehl-scratch/impl/review-c4-pair/.

DEFINITIONS (fixed before any number of this review was computed)
- g_b(X : Y | Z) = C_b(Z, X) / C_b(Z, Y), per tile (the lane's). It is linear in X's level: a capture that got
  k times the light reads k, before any detail.
- L(X : Y) per tile = Hann-weighted mean green of X over that of Y, each cut where the lane's field placed it on Z
  (whole-pixel offsets; a mean does not move with a sub-pixel shift or a blur). gn = g / L, the gain at equal
  level. Fooled by: a veil or flare that differs between apertures (raises the mean without detail), clipping.
- A_b(X : Y) = sqrt(P_b(X) / P_b(Y)) / L per tile, X and Y each cut where placed on Z: registration-free, because a
  shift does not change power. Fooled UP by the noisier arm (noise adds power) and by sharpening; noise is under
  1 % of B2 power on these tiles (B2 over 100 x the level's floor), more in B3.
- K_b(X : Y) = sqrt((P_b / P_B1)(X) / (P_b / P_B1)(Y)): spectral shape inside each tile; free of level and of
  registration. Fooled by noise and sharpening as A, and reads a uniform loss shared by B1 and b as nothing.
Medians over the lane's detail tiles (glint tiles separate), 5-95 % block bootstrap (512 px blocks, 400 draws).
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import c4an  # noqa: E402  (sets STEP_PAIR_RENDER / STEP_PAIR_AN to the lane's scratch before an is imported)
import an  # noqa: E402

LANE_AN = c4an.AN
RENDER = c4an.RENDER
RES = HERE.parent / 'results'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-c4-pair')
rng = np.random.default_rng(20261216)

SETS = {
    'rig': ('rigG1', 'rigG2', 'rigG3'),
    'off': ('G1-off', 'G2-off', 'G3-off'),
    'baseoff': ('G1base-off', 'G2base-off', 'G3base-off'),
    'fitG1': ('rigG1', 'G2-fitG1', 'G3-fitG1'),
    'p10': ('G1p10', 'G2p10', 'G3p10'),
    'p16': ('G1p16', 'G2p16', 'G3p16'),
    'p22': ('G1p22', 'G2p22', 'G3p22'),
}
BANDS = ('B1', 'B2', 'B3')


def sel_used():
    sel = c4an.load_sel()
    u = c4an.used(sel)
    return sel, u


def boot(v, blk, n=400):
    ok = np.isfinite(v)
    v, blk = v[ok], blk[ok]
    ub = np.unique(blk)
    idx = {b: np.nonzero(blk == b)[0] for b in ub}
    meds = [np.median(v[np.concatenate([idx[b] for b in rng.choice(ub, len(ub))])]) for _ in range(n)]
    return [round(float(np.percentile(meds, 5)), 4), round(float(np.percentile(meds, 95)), 4)]


def pairfile(Z, X, root=None):
    p = (root or LANE_AN / 'pairs') / ('%s__%s.npz' % (Z, X))
    return np.load(p)


def tile_means(tag, ys, xs, fy=None, fx=None, img=None):
    g = an.green(tag) if img is None else img
    iy = ys if fy is None else ys + np.rint(fy).astype(int)
    ix = xs if fx is None else xs + np.rint(fx).astype(int)
    H, W = g.shape
    iy = np.clip(iy, 0, H - an.S)
    ix = np.clip(ix, 0, W - an.S)
    w = an.WIN / an.WIN.sum()
    out = np.empty(len(ys))
    for i0 in range(0, len(ys), 4096):
        t = np.stack([g[y:y + an.S, x:x + an.S] for y, x in zip(iy[i0:i0 + 4096], ix[i0:i0 + 4096])])
        out[i0:i0 + len(t)] = (t * w).sum((1, 2))
    return out


def classes(sel, u):
    c = {k: sel['c_' + k][u] for k in ('detail', 'glint', 'dim', 'middle', 'bright')}
    return c


def summarise(vals, m, blk):
    v = vals[m]
    return dict(median=round(float(np.median(v)), 4), ci=boot(v, blk[m]), p10=round(float(np.percentile(v, 10)), 4),
                n=int(m.sum()))


def levelg():
    sel, u = sel_used()
    ys, xs = sel['ys'][u], sel['xs'][u]
    blk = (ys // 512) * 100 + xs // 512
    cls = classes(sel, u)
    foc = sel['foc'][u]
    det = cls['detail'] | cls['glint']
    out = {}
    cache = {}
    for sname, (A, B, C) in SETS.items():
        rows = {}
        if sname.startswith('p'):
            p = int(sname[1:])
            mid = 24175 + 8 * (p - 1) + 4
            cm = {'detail': det & np.isfinite(foc) & (np.abs(foc - mid) <= 12)}
        else:
            cm = {k: cls[k] for k in ('detail', 'glint', 'bright')}
        for name, (X, Y, Z) in (('f71_over_f8', (B, A, C)), ('null', (C, A, B)), ('f71_over_repeat', (B, C, A))):
            px, py = pairfile(Z, X), pairfile(Z, Y)
            key = lambda t, pp: (t, Z)  # noqa: E731
            if key(X, px) not in cache:
                cache[key(X, px)] = tile_means(X, ys, xs, px['fy'], px['fx'])
            if key(Y, py) not in cache:
                cache[key(Y, py)] = tile_means(Y, ys, xs, py['fy'], py['fx'])
            L = cache[key(X, px)] / cache[key(Y, py)]
            r = {}
            for cn, m in cm.items():
                r[cn] = {'L': summarise(L, m, blk)}
                for b in BANDS:
                    g = px['C_' + b] / py['C_' + b]
                    A_ = np.sqrt(px['PX_' + b] / py['PX_' + b]) / L
                    K = np.sqrt((px['PX_' + b] / px['PX_B1']) / (py['PX_' + b] / py['PX_B1']))
                    r[cn][b] = dict(g=summarise(g, m, blk), gn=summarise(g / L, m, blk), A=summarise(A_, m, blk),
                                    K=summarise(K, m, blk) if b != 'B1' else None)
            rows[name] = r
            d = r['detail']
            print('%-8s %-16s n %4d L %.4f | g B2 %.3f  gn B1 %.3f B2 %.3f %s B3 %.3f | A B2 %.3f B3 %.3f | K B2 %.3f B3 '
                  '%.3f' % (sname, name, d['L']['n'], d['L']['median'], d['B2']['g']['median'],
                            d['B1']['gn']['median'], d['B2']['gn']['median'], d['B2']['gn']['ci'],
                            d['B3']['gn']['median'], d['B2']['A']['median'], d['B3']['A']['median'],
                            d['B2']['K']['median'], d['B3']['K']['median']), flush=True)
        out[sname] = rows
        for k in [k for k in cache if k[0] in (A, B, C)]:
            pass
    RES.mkdir(parents=True, exist_ok=True)
    (RES / 'levelg.json').write_text(json.dumps(out, indent=1) + '\n')


# ---------------------------------------------------------------- plants
def pair_into(Z, Xs, outdir, Zimg=None):
    """c4an.pair, unchanged in method, writing into this review's scratch. Xs: list of (name, image)."""
    sel, u = sel_used()
    ys, xs = sel['ys'][u], sel['xs'][u]
    est = (sel['c_detail'] | sel['c_glint'])[u]
    if Zimg is None:
        Zimg = np.asarray(an.green(Z), dtype=np.float32)
    FZ = an.spectra(Zimg, ys, xs)
    box = c4an.box_of(sel)
    outdir.mkdir(parents=True, exist_ok=True)
    for name, Ximg in Xs:
        Ximg = Ximg() if callable(Ximg) else Ximg
        gm = an.geom(Zimg, Ximg, box)
        field = an.local_field(Zimg, Ximg, gm, ys, xs, est)
        FX = an.cut(Ximg, gm, ys, xs, field[:2])
        ry, rx = an.refine(FZ, FX)
        FX *= np.exp(2j * np.pi * (an.FY[None] * ry[:, None, None] + an.FX[None] * rx[:, None, None])).astype(
            np.complex64)
        o = dict(ys=ys, xs=xs, ry=ry, rx=rx, fy=field[0], fx=field[1])
        Cr = (FZ * np.conj(FX)).real
        for k, m in c4an.MASK.items():
            o['C_' + k] = Cr[:, m].sum(1)
            o['PZ_' + k] = (np.abs(FZ[:, m]) ** 2).sum(1)
            o['PX_' + k] = (np.abs(FX[:, m]) ** 2).sum(1)
        np.savez(outdir / ('%s__%s.npz' % (Z, name)), **o)
        info = dict(Z=Z, X=name, geom=gm, field=field[2],
                    refine_rms=float(np.sqrt(np.mean((ry ** 2 + rx ** 2)[est]))))
        (outdir / ('%s__%s.json' % (Z, name))).write_text(json.dumps(info, indent=1) + '\n')
        print('  %s on %s: affine rms %.3f, field scatter %.3f, refine rms %.3f' % (
            name, Z, gm['rms'], field[2]['scatter_rms'], info['refine_rms']), flush=True)
        del Cr, FX, Ximg


def warp(img, box, dy, dx):
    from scipy.ndimage import map_coordinates
    y0, y1, x0, x1 = box
    yy, xx = np.meshgrid(np.arange(y0, y1, dtype=np.float32), np.arange(x0, x1, dtype=np.float32), indexing='ij')
    crop = np.asarray(img[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8], dtype=np.float64)
    oy, ox = max(0, y0 - 8), max(0, x0 - 8)
    w = map_coordinates(crop, [yy - oy + dy, xx - ox + dx], order=3, mode='reflect', prefilter=True)
    out = np.array(img, dtype=np.float32, copy=True)
    out[y0:y1, x0:x1] = w.astype(np.float32)
    return out


def smooth_field(shape, sigma, rms, seed):
    from scipy.ndimage import gaussian_filter
    r = np.random.default_rng(seed)
    f = []
    for _ in range(2):
        n = gaussian_filter(r.standard_normal(shape), sigma, mode='wrap')
        f.append(n)
    mag = np.sqrt(np.mean(f[0] ** 2 + f[1] ** 2))
    return [(v * rms / mag).astype(np.float32) for v in f]


def plants():
    sel, u = sel_used()
    box = c4an.box_of(sel)
    y0, y1, x0, x1 = box
    H, W = 6336, 9504
    y1, x1 = min(y1, H), min(x1, W)
    box = (y0, y1, x0, x1)
    G1 = np.asarray(an.green('rigG1'), dtype=np.float32)
    shape = (y1 - y0, x1 - x0)
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    yy, xx = np.meshgrid(np.arange(y0, y1, dtype=np.float32), np.arange(x0, x1, dtype=np.float32), indexing='ij')

    def mk(kind):
        def f():
            if kind == 'level0.953':
                return G1 * np.float32(0.953)
            if kind == 'blur0.3':
                B = G1.copy()
                B[y0:y1, x0:x1] = c4an.gauss_filter(G1, 0.3, box).astype(np.float32)
                return B
            if kind == 'shift0.3':
                return warp(G1, box, np.float32(0.3 / np.sqrt(2)), np.float32(0.3 / np.sqrt(2)))
            if kind.startswith('warp'):
                sig = float(kind[4:].split('-')[0])
                rms = float(kind.split('-')[1])
                dy, dx = smooth_field(shape, sig, rms, 7 + int(sig))
                return warp(G1, box, dy, dx)
            if kind == 'scale1.0005':
                s = np.float32(0.0005)
                return warp(G1, box, (yy - cy) * s, (xx - cx) * s)
            raise ValueError(kind)
        return f
    kinds = ['level0.953', 'blur0.3', 'shift0.3', 'warp4-0.3', 'warp8-0.3', 'warp32-0.3', 'warp8-0.15',
             'scale1.0005']
    outdir = SCR / 'pairs'
    for Z in ('rigG3', 'rigG2'):
        Zimg = np.asarray(an.green(Z), dtype=np.float32)
        pair_into(Z, [('rigG1', G1)] + [(k, mk(k)) for k in kinds], outdir, Zimg=Zimg)
        del Zimg
    # read: g(plant : G1 | Z), gn, A, K, against the same computation on rigG1 itself
    ys, xs = sel['ys'][u], sel['xs'][u]
    blk = (ys // 512) * 100 + xs // 512
    det = sel['c_detail'][u]
    res = {}
    lane = {Z: pairfile(Z, 'rigG1') for Z in ('rigG3', 'rigG2')}
    for Z in ('rigG3', 'rigG2'):
        py = pairfile(Z, 'rigG1', outdir)
        same = {b: float(np.max(np.abs(py['C_' + b] / lane[Z]['C_' + b] - 1))) for b in BANDS}
        res['repro_rigG1_on_%s_max_rel_diff' % Z] = same
        mY = tile_means('rigG1', ys, xs, py['fy'], py['fx'], img=G1)
        for k in kinds:
            px = pairfile(Z, k, outdir)
            img = mk(k)()
            mX = tile_means(k, ys, xs, px['fy'], px['fx'], img=img)
            del img
            L = mX / mY
            r = {'L': summarise(L, det, blk)}
            for b in BANDS:
                g = px['C_' + b] / py['C_' + b]
                r[b] = dict(g=summarise(g, det, blk), gn=summarise(g / L, det, blk),
                            A=summarise(np.sqrt(px['PX_' + b] / py['PX_' + b]) / L, det, blk),
                            K=summarise(np.sqrt((px['PX_' + b] / px['PX_B1']) / (py['PX_' + b] / py['PX_B1'])), det,
                                        blk) if b != 'B1' else None)
            res['%s via %s' % (k, Z)] = r
            print('%-12s via %s: L %.4f g B2 %.4f B3 %.4f | gn B2 %.4f B3 %.4f | A B2 %.4f B3 %.4f | K B2 %.4f B3 %.4f'
                  % (k, Z, r['L']['median'], r['B2']['g']['median'], r['B3']['g']['median'], r['B2']['gn']['median'],
                     r['B3']['gn']['median'], r['B2']['A']['median'], r['B3']['A']['median'], r['B2']['K']['median'],
                     r['B3']['K']['median']), flush=True)
    print('rigG1 through this review\'s pair vs the lane\'s, max relative C difference', res['repro_rigG1_on_rigG3_max_rel_diff'])
    (RES / 'plants.json').write_text(json.dumps(res, indent=1) + '\n')


# ---------------------------------------------------------------- within-tile registration
Q = 32
fq = np.fft.fftfreq(Q)
QY, QX = np.meshgrid(fq, fq, indexing='ij')
QR = np.hypot(QY, QX)
QLOW = (QR > 0.03) & (QR < 0.26)
QWIN = np.outer(np.hanning(Q), np.hanning(Q)).astype(np.float32)


def qspec(img, ys, xs, sy=None, sx=None):
    if sy is None:
        sy = np.zeros(len(ys))
        sx = np.zeros(len(ys))
    iy, ix = np.rint(sy).astype(int), np.rint(sx).astype(int)
    t = np.stack([img[y + a:y + a + Q, x + b:x + b + Q] for y, x, a, b in zip(ys, xs, iy, ix)]).astype(np.float32)
    t -= t.mean((1, 2), keepdims=True)
    F = np.fft.fft2(t * QWIN)
    F *= np.exp(2j * np.pi * (QY[None] * (sy - iy)[:, None, None] + QX[None] * (sx - ix)[:, None, None]))
    return F


def slope(FZ, FX):
    Qc = (FX * np.conj(FZ))[:, QLOW]
    w = np.abs(Qc)
    fy, fx = QY[QLOW][None], QX[QLOW][None]
    a11, a12, a22 = (w * fy * fy).sum(1), (w * fy * fx).sum(1), (w * fx * fx).sum(1)
    det = a11 * a22 - a12 ** 2 + 1e-30
    ry = np.zeros(len(Qc))
    rx = np.zeros(len(Qc))
    for _ in range(3):
        ph = np.angle(Qc * np.exp(2j * np.pi * (fy * ry[:, None] + fx * rx[:, None])))
        b1 = -(w * fy * ph).sum(1) / (2 * np.pi)
        b2 = -(w * fx * ph).sum(1) / (2 * np.pi)
        ry = ry + (a22 * b1 - a12 * b2) / det
        rx = rx + (a11 * b2 - a12 * b1) / det
    return ry, rx


def subreg_one(Zimg, Ximg, pf, det_idx, ys, xs):
    """Quadrant shifts of X against Z inside each detail tile, after the lane's field and refinement. Returns the
    rms over tiles of the quadrant shift about the tile's own mean quadrant shift (per component, px)."""
    sy = pf['fy'] + pf['ry']
    sx = pf['fx'] + pf['rx']
    qs = []
    for oy, ox in ((0, 0), (0, 32), (32, 0), (32, 32)):
        y = ys[det_idx] + oy
        x = xs[det_idx] + ox
        FZ = qspec(Zimg, y, x)
        FX = qspec(Ximg, y, x, sy[det_idx], sx[det_idx])
        qs.append(np.stack(slope(FZ, FX), 1))
    qs = np.stack(qs, 1)  # (n, 4, 2)
    dev = qs - qs.mean(1, keepdims=True)
    ok = np.all(np.abs(qs) < 1.0, axis=(1, 2))
    return dict(n=int(ok.sum()), quad_rms_about_tile=float(np.sqrt(np.mean(dev[ok] ** 2)) * np.sqrt(4 / 3)),
                tile_mean_rms=float(np.sqrt(np.mean(qs[ok].mean(1) ** 2))))


def subreg():
    sel, u = sel_used()
    ys, xs = sel['ys'][u], sel['xs'][u]
    det_idx = np.nonzero(sel['c_detail'][u])[0]
    out = {}
    cases = [('rigG1', 'rigG2', None), ('rigG1', 'rigG3', None), ('rigG3', 'rigG2', None), ('rigG2', 'rigG1', None),
             ('rigG3', 'rigG1', None), ('rigG2', 'rigG3', None),
             ('G1-off', 'G2-off', None), ('G1-off', 'G3-off', None), ('G3-off', 'G2-off', None)]
    imgs = {}

    def img(t):
        if t not in imgs:
            if len(imgs) > 3:
                imgs.pop(next(iter(imgs)))
            imgs[t] = np.asarray(an.green(t), dtype=np.float32)
        return imgs[t]
    for Z, X, _ in cases:
        r = subreg_one(img(Z), img(X), pairfile(Z, X), det_idx, ys, xs)
        out['%s on %s' % (X, Z)] = r
        print('%-10s on %-8s quadrant rms about tile %.4f px (per component), tile mean %.4f, n %d' % (
            X, Z, r['quad_rms_about_tile'], r['tile_mean_rms'], r['n']), flush=True)
    # plants, if made: the same measure sees a planted warp
    pdir = SCR / 'pairs'
    if (pdir / 'rigG3__warp8-0.3.npz').exists():
        global_plants = {}
        sel_box = c4an.box_of(sel)
        G1 = img('rigG1')
        y0, y1, x0, x1 = sel_box
        y1, x1 = min(y1, 6336), min(x1, 9504)
        shape = (y1 - y0, x1 - x0)
        for k in ('rigG1', 'shift0.3', 'warp8-0.3', 'warp32-0.3'):
            if k == 'rigG1':
                Ximg = G1
            elif k == 'shift0.3':
                Ximg = warp(G1, (y0, y1, x0, x1), np.float32(0.3 / np.sqrt(2)), np.float32(0.3 / np.sqrt(2)))
            else:
                sig = float(k[4:].split('-')[0])
                dy, dx = smooth_field(shape, sig, 0.3, 7 + int(sig))
                Ximg = warp(G1, (y0, y1, x0, x1), dy, dx)
            r = subreg_one(img('rigG3'), Ximg, np.load(pdir / ('rigG3__%s.npz' % k)), det_idx, ys, xs)
            out['plant %s on rigG3' % k] = r
            print('plant %-10s on rigG3 quadrant rms about tile %.4f px, tile mean %.4f' % (
                k, r['quad_rms_about_tile'], r['tile_mean_rms']), flush=True)
            del Ximg
    (RES / 'subreg.json').write_text(json.dumps(out, indent=1) + '\n')


# ---------------------------------------------------------------- own estimator
def mine():
    """g(G2 : G1 | G3) and the null g(G3 : G1 | G2) with this review's own placement: a coarse affine from 512 px
    phase correlation (skimage, upsample 20) by least squares, then each 64 px tile registered on its own by
    skimage phase_cross_correlation (upsample 50) on the 96 px window around it, the sub-pixel part applied as a
    Fourier phase. Spectra: Hann 64 px, mean removed, the lane's band edges. Tiles: the lane's detail tiles."""
    from skimage.registration import phase_cross_correlation as pcc
    sel, u = sel_used()
    ys, xs = sel['ys'][u], sel['xs'][u]
    det = sel['c_detail'][u]
    ys, xs = ys[det], xs[det]
    blk = (ys // 512) * 100 + xs // 512
    S = 64
    f1 = np.fft.fftfreq(S)
    FY, FX = np.meshgrid(f1, f1, indexing='ij')
    FR = np.hypot(FY, FX)
    M = {'B1': (FR >= 0.06) & (FR < 0.15), 'B2': (FR >= 0.15) & (FR < 0.30), 'B3': (FR >= 0.30) & (FR < 0.41)}
    WIN = np.outer(np.hanning(S), np.hanning(S))
    imgs = {t: np.asarray(an.green(t), dtype=np.float32) for t in ('rigG1', 'rigG2', 'rigG3')}

    def affine(Z, X):
        pts, sh = [], []
        H, W = Z.shape
        for y in range(256, H - 768, 512):
            for x in range(256, W - 768, 512):
                a, b = Z[y:y + 512, x:x + 512], X[y:y + 512, x:x + 512]
                if a.std() < 2e-4:
                    continue
                s, err, _ = pcc(a, b, upsample_factor=20, normalization=None)
                if np.all(np.abs(s) < 24):
                    pts.append((y + 256, x + 256))
                    sh.append(-s)   # X(p + d) = Z(p)
        P = np.array([[1.0, y, x] for y, x in pts])
        Sh = np.array(sh)
        keep = np.ones(len(P), bool)
        for _ in range(3):
            cy = np.linalg.lstsq(P[keep], Sh[keep, 0], rcond=None)[0]
            cx = np.linalg.lstsq(P[keep], Sh[keep, 1], rcond=None)[0]
            res = np.hypot(P @ cy - Sh[:, 0], P @ cx - Sh[:, 1])
            keep = res < max(3 * 1.4826 * np.median(res[keep]), 0.3)
        return cy, cx, float(np.sqrt(np.mean(res[keep] ** 2)))

    def tilespec(img, y, x):
        t = img[y:y + S, x:x + S].astype(np.float64)
        return np.fft.fft2((t - t.mean()) * WIN)

    def placed(Z, X, cy, cx):
        Cs = {b: np.empty(len(ys)) for b in M}
        shifts = np.empty((len(ys), 2))
        for i, (y, x) in enumerate(zip(ys, xs)):
            dy = cy[0] + cy[1] * (y + 32) + cy[2] * (x + 32)
            dx = cx[0] + cx[1] * (y + 32) + cx[2] * (x + 32)
            iy, ix = int(round(dy)), int(round(dx))
            a = Z[y - 16:y + S + 16, x - 16:x + S + 16]
            b = X[y - 16 + iy:y + S + 16 + iy, x - 16 + ix:x + S + 16 + ix]
            w96 = np.outer(np.hanning(96), np.hanning(96))
            s, _, _ = pcc((a - a.mean()) * w96, (b - b.mean()) * w96, upsample_factor=50, normalization=None)
            ry, rx = -s[0], -s[1]
            if abs(ry) > 3 or abs(rx) > 3:
                ry, rx = 0.0, 0.0
            jy, jx = int(round(ry)), int(round(rx))
            FZ = tilespec(Z, y, x)
            FXt = tilespec(X, y + iy + jy, x + ix + jx)
            FXt *= np.exp(2j * np.pi * (FY * (ry - jy) + FX * (rx - jx)))
            Cr = (FZ * np.conj(FXt)).real
            for b, m in M.items():
                Cs[b][i] = Cr[m].sum()
            shifts[i] = (ry, rx)
        return Cs, shifts
    out = {}
    for name, (X, Y, Z) in (('f71_over_f8', ('rigG2', 'rigG1', 'rigG3')), ('null', ('rigG3', 'rigG1', 'rigG2'))):
        cyX, cxX, rmsX = affine(imgs[Z], imgs[X])
        cyY, cxY, rmsY = affine(imgs[Z], imgs[Y])
        CX, sX = placed(imgs[Z], imgs[X], cyX, cxX)
        CY, sY = placed(imgs[Z], imgs[Y], cyY, cxY)
        r = dict(affine_rms=[rmsX, rmsY])
        for b in M:
            g = CX[b] / CY[b]
            r[b] = dict(median=round(float(np.median(g)), 4), ci=boot(g, blk))
        out[name] = r
        print('mine %-12s B1 %.4f B2 %.4f %s B3 %.4f (affine rms %.2f %.2f px)' % (
            name, r['B1']['median'], r['B2']['median'], r['B2']['ci'], r['B3']['median'], rmsX, rmsY), flush=True)
    (RES / 'mine.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    {'levelg': levelg, 'plants': plants, 'subreg': subreg, 'mine': mine}[sys.argv[1]]()
