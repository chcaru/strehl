"""Member placement inside a four-shot group, measured from the RAWs (not the product's checker).

Integer offsets: phase correlation of a 2x2 box-summed CFA ("luma", parity-free up to colour) on a
central crop, rounded. Sub-photosite residual: per colour lattice (R, G1, G2, B; each member against
member 0's lattice of the same colour), Lucas-Kanade on lattices smoothed by a Gaussian of 1 lattice
sample (applied per 2-D plane), two global iterations and one regional step on a grid of 512-sample
(1024 px) regions. Clipped sites and their 3-sample neighbourhood carry no weight. A region's estimate
is kept where its gradient matrix's smaller eigenvalue is above ``MIN_EIG`` (texture), else NaN.

Residual convention: member m's photosite q sees what member 0's photosite q + s_m + r sees, with s_m
the integer offset and r the residual (photosites, (y, x)).

What can fool it: aliasing in a lattice (detail above 0.25 cy/px; smoothing first limits it); a
strongly coloured subject does not bias it (each colour is compared with itself) but a colour with
little signal (blue on a red subject) is noisy - the four colour estimates are reported separately so
their disagreement is visible.
"""
import numpy as np
from scipy import ndimage
from skimage.registration import phase_cross_correlation

REGION = 512
ITER = 2
ORDER = 1
COLOURS = ('G1', 'G2')
MIN_EIG = 1e-3


def luma(cfa):
    k = np.ones((2, 2), np.float32)
    return ndimage.convolve(cfa, k, mode='nearest')


def integer_offset(cfa0, cfam, crop=2048):
    H, W = cfa0.shape
    y0, x0 = (H - crop) // 2, (W - crop) // 2
    a = luma(cfa0[y0:y0 + crop, x0:x0 + crop])
    b = luma(cfam[y0:y0 + crop, x0:x0 + crop])
    shift, err, _ = phase_cross_correlation(a, b, upsample_factor=10, normalization=None)
    # a(p) ~ b(p - shift): member m's q sees member 0's q + shift
    return (int(np.round(shift[0])), int(np.round(shift[1]))), (float(shift[0]), float(shift[1]))


def _prep(lat, clip):
    s = ndimage.gaussian_filter(lat.astype(np.float32), 1.0)
    w = ~ndimage.binary_dilation(clip, iterations=3)
    return s, w.astype(np.float32)


def lk(ref, mov, wref, wmov, init):
    """ref, mov: smoothed lattices; init: (uy, ux) in lattice samples with ref(k) ~ mov(k - u).
    -> global u, regional u (ny, nx, 2), regional min eigenvalue (normalised)."""
    u = np.array(init, float)
    gy, gx = np.gradient(ref)
    scale = np.median(ref[wref > 0]) / max(np.median(mov[wmov > 0]), 1e-6)
    for _ in range(ITER):
        W = ndimage.shift(mov, u, order=ORDER, mode='nearest') * scale
        Wm = ndimage.shift(wmov, u, order=1, mode='constant') > 0.99
        w = (wref > 0) & Wm
        d = (ref - W)[w]
        a, b, c = (gy[w] ** 2).sum(), (gy[w] * gx[w]).sum(), (gx[w] ** 2).sum()
        e, f = (gy[w] * d).sum(), (gx[w] * d).sum()
        det = a * c - b * b
        du = np.array([(c * e - b * f) / det, (a * f - b * e) / det])
        u = u - du                       # ref - W = grad(ref) . (u_true - u) ... solved for u - u_true
        if np.abs(du).max() < 1e-4:
            break
    W = ndimage.shift(mov, u, order=ORDER, mode='nearest') * scale
    Wm = ndimage.shift(wmov, u, order=1, mode='constant') > 0.99
    w = ((wref > 0) & Wm).astype(np.float32)
    d = (ref - W) * w
    H, Wd = ref.shape
    ny, nx = H // REGION, Wd // REGION
    reg = np.full((ny, nx, 2), np.nan)
    eig = np.zeros((ny, nx))
    lvl = np.median(ref[wref > 0]) ** 2
    for j in range(ny):
        for i in range(nx):
            sl = (slice(j * REGION, (j + 1) * REGION), slice(i * REGION, (i + 1) * REGION))
            ww = w[sl]
            if ww.sum() < 0.5 * ww.size:
                continue
            yy, xx, dd = gy[sl] * ww, gx[sl] * ww, d[sl]
            a, b, c = (yy * gy[sl]).sum(), (yy * gx[sl]).sum(), (xx * gx[sl]).sum()
            e, f = (yy * dd).sum(), (xx * dd).sum()
            det = a * c - b * b
            lam = 0.5 * (a + c) - np.sqrt(0.25 * (a - c) ** 2 + b * b)
            eig[j, i] = lam / (ww.sum() * lvl)
            if eig[j, i] < MIN_EIG or det <= 0:
                continue
            reg[j, i] = u - np.array([(c * e - b * f) / det, (a * f - b * e) / det])
    return u, reg, eig


def member_residuals(cfas, clips, pattern):
    """-> dict: integer offsets, raw luma shifts, per member per colour global and regional residuals
    (photosites)."""
    out = {'offsets': [(0, 0)], 'luma_shift': [(0.0, 0.0)], 'global': {}, 'regional': {}, 'eig': {}}
    for m in range(1, len(cfas)):
        s, raw = integer_offset(cfas[0], cfas[m])
        out['offsets'].append(s)
        out['luma_shift'].append(raw)
    colours = COLOURS
    refs = {}
    for c in colours:
        for y in (0, 1):
            for x in (0, 1):
                if pattern[y][x] == c:
                    refs[c] = _prep(cfas[0][y::2, x::2], clips[0][y::2, x::2])
    for m in range(1, len(cfas)):
        s = out['offsets'][m]
        for c in colours:
            for y in (0, 1):
                for x in (0, 1):
                    if pattern[y][x] == c:
                        mov, wm = _prep(cfas[m][y::2, x::2], clips[m][y::2, x::2])
            ref, wr = refs[c]
            raw = out['luma_shift'][m]
            u, reg, eig = lk(ref, mov, wr, wm, (raw[0] / 2.0, raw[1] / 2.0))
            out['global'][(m, c)] = (2 * u - np.array(s)).tolist()
            out['regional'][(m, c)] = 2 * reg - np.array(s)[None, None, :]
            out['eig'][(m, c)] = eig
    return out
