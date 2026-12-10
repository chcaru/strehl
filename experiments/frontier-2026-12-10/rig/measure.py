"""Shared measurements for the rig lane's analyses (night of 2026-12-07).

- frames_of(folder): (focus, name, group_id, member_index, shutter, event unix_ms) per RAW from the capture's events.jsonl.
- load(folder, name): restore one archived RAW to scratch and decode it (rawpy; raw_image_visible is
  copied inside the RawPy context, raws.py of the 2026-12-05 survey), then delete the restored ARW.
- Registration (twin-register.py of the 2026-12-05 survey, unchanged): per 512 px tile the shift from
  the phase of the cross-power spectrum (0.02 to 0.20 cycles/px), a similarity about the frame centre
  fitted by iterated reweighting; `plant` applies a known similarity for the control.
- Contrast (aperture-sharpness.py of the survey): per 128 x 128 tile of the green lattices, the
  cross-spectrum of the two green lattices (noise is independent between them, so it averages out),
  de-phased by their half-sample offset, per ring, over the squared mean level; rows/columns within
  one bin of an axis left out (banding is common to both lattices); a soft glint mask.
- Through-focus fit: per tile, a parabola in log contrast power against focus over EVERY sample whose
  power is at least a quarter of the tile's largest (a Gaussian peak fitted on its whole upper part,
  never three points); the peak must lie inside the samples by 1.5 steps.
- Focus offset of one frame against a fitted sweep: the shift delta (units) that makes the frame's
  per-tile log power agree with the sweep's fitted curves at (position - delta), minimised over a
  0.05-unit grid with a Huber loss, using tiles on the flanks (|slope| large) and inside the curve.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'improvement-opportunities-2026-12-05' / 'analysis'))
import raws  # noqa: E402

RAWDIR = pathlib.Path('C:/strehl-scratch/frontier/rig/raw')


def frames_of(folder):
    rows = []
    for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        focus = {(f['group_id'], f['member_index']): f['focus'] for f in e['data']['response']['camera_reply']['files']}
        for f in e['data']['response']['files']:
            rows.append((focus[f['group_id'], f['member_index']], f['name'], f['group_id'], f['member_index'],
                         (e['data'].get('exposure') or {}).get('shutter'), e.get('unix_ms')))
    rows.sort(key=lambda r: r[1])
    return rows


def load(folder, name):
    RAWDIR.mkdir(parents=True, exist_ok=True)
    straw = pathlib.Path(folder) / (name + '.straw')
    dst = RAWDIR / (pathlib.Path(folder).name + '-' + name)
    arw = raws.restore(straw, dst)
    try:
        return raws.load(arw)
    finally:
        arw.unlink()
        dst.rmdir()


# ---------------------------------------------------------------- registration (twin-register.py)
T = 512
WIN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
FY = np.fft.fftfreq(T)[:, None] * np.ones((1, T))
FX = np.fft.fftfreq(T)[None, :] * np.ones((T, 1))
R = np.hypot(FY, FX)
BAND = (R > 0.02) & (R < 0.20)


def luma(d):
    k = np.array([1, 2, 1], np.float32) / 4
    a = ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest')
    return ndimage.convolve1d(a, k, axis=1, mode='nearest')


def tile_shift(a, b):
    """Shift (dy, dx) such that a(x) ~ b(x - d): how far a's content sits from b's, in px."""
    fa = np.fft.fft2((a - a.mean()) * WIN)
    fb = np.fft.fft2((b - b.mean()) * WIN)
    c = fa * np.conj(fb)
    w = np.abs(c)[BAND]
    corr = np.fft.ifft2(c / (np.abs(c) + 1e-6)).real
    py, px = np.unravel_index(np.argmax(corr), corr.shape)
    py = py - T if py > T // 2 else py
    px = px - T if px > T // 2 else px
    ph = np.angle(c)[BAND]
    resid = np.angle(np.exp(1j * (ph + 2 * np.pi * (FY[BAND] * py + FX[BAND] * px))))
    A = -np.stack([FY[BAND], FX[BAND]], 1) * 2 * np.pi
    sol, *_ = np.linalg.lstsq(A * w[:, None], resid * w, rcond=None)
    return py + sol[0], px + sol[1]


def pick_tiles(ref, count=140, other=None):
    """Tiles with the most fine structure; with `other`, the smaller of the two frames' energies counts."""
    h, w = ref.shape

    def hp(img):
        return np.abs(ndimage.gaussian_filter(img, 1.5) - ndimage.gaussian_filter(img, 4))
    e1 = hp(ref)
    e2 = hp(other) if other is not None else None
    cand = []
    for y in range(T // 2, h - T - T // 2, T // 2):
        for x in range(T // 2, w - T - T // 2, T // 2):
            v = float(e1[y:y + T, x:x + T].mean())
            if e2 is not None:
                v = min(v, float(e2[y:y + T, x:x + T].mean()))
            cand.append((v, y, x))
    cand.sort(reverse=True)
    floor = np.median([c[0] for c in cand])
    sel = [(y, x) for e, y, x in cand[:count] if e > 2.5 * floor]
    if len(sel) < 40:
        # 2026-12-09: a scene textured everywhere (PLA + razor) has no tile at 2.5x the median: take
        # the `count` most textured half-overlapping tiles instead
        sel = [(y, x) for e, y, x in cand[:count]]
    return sel


def fit_similarity(pts, d, shape):
    cy, cx = shape[0] / 2, shape[1] / 2
    y, x = pts[:, 0] - cy, pts[:, 1] - cx
    n = len(pts)
    A = np.zeros((2 * n, 4))
    A[:n, 0] = 1; A[:n, 2] = y; A[:n, 3] = x
    A[n:, 1] = 1; A[n:, 2] = x; A[n:, 3] = -y
    b = np.concatenate([d[:, 0], d[:, 1]])
    wt = np.ones(2 * n)
    for _ in range(8):
        sol, *_ = np.linalg.lstsq(A * wt[:, None], b * wt, rcond=None)
        res = b - A @ sol
        s = 1.4826 * np.median(np.abs(res)) + 1e-4
        wt = 1 / np.maximum(1, np.abs(res) / (2.5 * s))
    res2 = np.stack([res[:n], res[n:]], 1)
    # formal errors from the tile scatter
    cov = np.linalg.pinv(A.T @ A) * float(np.mean(res ** 2))
    se = np.sqrt(np.diag(cov))
    return {'ty': float(sol[0]), 'tx': float(sol[1]), 'scale_ppm': float(sol[2] * 1e6), 'rot_urad': float(sol[3] * 1e6),
            'se_ty': float(se[0]), 'se_tx': float(se[1]), 'se_scale_ppm': float(se[2] * 1e6),
            'resid_rms': float(np.sqrt((res2 ** 2).mean())), 'resid_mad': float(1.4826 * np.median(np.abs(res2))),
            'tiles': int(n)}, res2


def register(ref, img, tiles):
    d = np.array([tile_shift(img[y:y + T, x:x + T], ref[y:y + T, x:x + T]) for y, x in tiles])
    pts = np.array([(y + T / 2, x + T / 2) for y, x in tiles])
    return fit_similarity(pts, d, ref.shape)


def plant(ref, scale, rot, ty, tx):
    h, w = ref.shape
    cy, cx = h / 2, w / 2
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    y, x = yy - cy - ty, xx - cx - tx
    qy = cy + (1 - scale) * y - rot * x
    qx = cx + (1 - scale) * x + rot * y
    return ndimage.map_coordinates(ref, [qy, qx], order=3, mode='nearest')


def control(ref, tiles):
    planted = plant(ref, 150e-6, 80e-6, 0.40, -0.25)
    fit, _ = register(ref, planted, tiles)
    return {'planted': {'scale_ppm': 150, 'rot_urad': 80, 'ty': 0.40, 'tx': -0.25},
            'read': {k: round(v, 4) for k, v in fit.items()}}


# ---------------------------------------------------------------- contrast (aperture-sharpness.py)
TC = 128
EDGES = np.array([0.03, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50])  # cycles per lattice sample (half per px)
GLINT = 2500.0


def greens(d):
    sites = [(y, x) for y in (0, 1) for x in (0, 1) if d['colours'][d['pattern'][y, x]] == 'G']
    g = np.stack([d['cfa'][y::2, x::2] for y, x in sites]).astype(np.float32)
    delta = ((sites[1][0] - sites[0][0]) / 2, (sites[1][1] - sites[0][1]) / 2)
    return g, delta


class Contrast:
    def __init__(self, shape, delta, keep=None):
        H, W = shape
        self.ny, self.nx = H // TC, W // TC
        fy = np.fft.fftfreq(TC)[:, None]
        fx = np.fft.fftfreq(TC)[None, :]
        fr = np.hypot(fy, fx)
        self.dephase = np.exp(2j * np.pi * (fy * delta[0] + fx * delta[1]))
        ring = np.digitize(fr, EDGES) - 1
        ring[(fr < EDGES[0]) | (fr >= EDGES[-1])] = -1
        ring[(np.abs(fy * TC) < 1.5) | (np.abs(fx * TC) < 1.5)] = -1
        self.ring = ring
        self.nb = len(EDGES) - 1
        self.hann = np.outer(np.hanning(TC), np.hanning(TC)).astype(np.float32)
        self.keep = keep if keep is not None else np.ones((H, W), np.float32)

    def tiles(self, a):
        ny, nx = self.ny, self.nx
        return a[:ny * TC, :nx * TC].reshape(ny, TC, nx, TC).transpose(0, 2, 1, 3)

    def powers(self, g):
        """g (2,H,W) -> cross (ny,nx,nb), level (ny,nx)."""
        k = self.tiles(self.keep)
        a, b = self.tiles(g[0]), self.tiles(g[1])
        ks = k.sum((2, 3))
        m = ((a + b) * k).sum((2, 3)) / np.maximum(2 * ks, 1)
        w = k * self.hann
        fa = np.fft.fft2((a - m[..., None, None]) * w)
        fb = np.fft.fft2((b - m[..., None, None]) * w)
        c = (fa * np.conj(fb) * self.dephase).real
        norm = (w ** 2).sum((2, 3)) * np.maximum(m, 1e-3) ** 2
        with np.errstate(invalid='ignore', divide='ignore'):
            cross = np.stack([c[..., self.ring == r].sum(-1) for r in range(self.nb)], 2) / norm[..., None]
        cross[~np.isfinite(cross)] = 0.0  # a tile the glint mask empties carries nothing
        cross[ks < 0.5 * TC * TC] = 0.0  # nor one that lost half its weight to the mask
        return cross, m


def glint_keep(g_list, grow=13, soft=3.0):
    mask = None
    for g in g_list:
        m = (g > GLINT).any(0)
        mask = m if mask is None else (mask | m)
    mask = ndimage.binary_dilation(mask, iterations=grow)
    return ndimage.gaussian_filter((~mask).astype(np.float32), soft)


def fit_curves(z, p, min_points=5):
    """z (F,), p (F, n) contrast power -> per tile (a, b, c) of log p = a + b u + c u^2 with u = z - zmid,
    peak z0, width (FWHM of the power), valid. Fitted over every sample at or above a quarter of the peak."""
    z = np.asarray(z, float)
    zm = z.mean()
    u = z - zm
    F, n = p.shape
    lp = np.log(np.maximum(p, 1e-30))
    top = p.max(0)
    use = (p >= 0.25 * top[None, :]) & (p > 0)
    coef = np.full((n, 3), np.nan)
    for i in range(n):
        s = use[:, i]
        if s.sum() < min_points:
            continue
        A = np.stack([np.ones(s.sum()), u[s], u[s] ** 2], 1)
        coef[i], *_ = np.linalg.lstsq(A, lp[s, i], rcond=None)
    with np.errstate(invalid='ignore', divide='ignore'):
        u0 = -coef[:, 1] / (2 * coef[:, 2])
        fwhm = 2 * np.sqrt(np.log(2) / -coef[:, 2])
    step = np.median(np.diff(z))
    valid = np.isfinite(u0) & (coef[:, 2] < 0) & (u0 > u.min() + 1.5 * step) & (u0 < u.max() - 1.5 * step) & (top > 0)
    return {'coef': coef, 'zmid': zm, 'z0': u0 + zm, 'fwhm': fwhm, 'valid': valid, 'top': top}


def curve_at(fit, z):
    u = np.asarray(z, float) - fit['zmid']
    c = fit['coef']
    return c[:, 0] + c[:, 1] * u + c[:, 2] * u ** 2


def flank_tiles(z, logP, position, min_slope=0.01, floor=0.15):
    """Tiles whose measured log power changes by at least min_slope per unit around `position` (mean
    |slope| of the two sweep intervals nearest it) and stands above `floor` of the tile's peak there."""
    z = np.asarray(z, float)
    j = int(np.clip(np.searchsorted(z, position), 1, len(z) - 1))
    lo, hi = max(0, j - 2), min(len(z) - 1, j + 1)
    slope = (logP[hi] - logP[lo]) / (z[hi] - z[lo])
    here = np.array([np.interp(position, z, logP[:, i]) for i in range(logP.shape[1])])
    return (np.abs(slope) >= min_slope) & (here >= logP.max(0) + np.log(floor)) & np.isfinite(slope)


def focus_offset_interp(z, logP, position, logp, use, span=20.0, boots=60):
    """delta (units) such that logp ~ logP(position - delta) + g, where logP (F, n) is a measured sweep
    (per tile log contrast power at the sweep positions z, linearly interpolated), g a common log gain
    (the median residual), minimised in L1 over the tiles `use` on a 0.05-unit grid. Bootstrap error
    over tiles. Positions outside the sweep are not extrapolated (the grid is clipped)."""
    z = np.asarray(z, float)
    deltas = np.arange(-span, span + 1e-9, 0.05)
    deltas = deltas[(position - deltas >= z[0]) & (position - deltas <= z[-1])]
    idx = np.nonzero(use & np.isfinite(logp))[0]
    # model table: for each delta, each used tile
    zq = position - deltas
    k = np.clip(np.searchsorted(z, zq) - 1, 0, len(z) - 2)
    w = (zq - z[k]) / (z[k + 1] - z[k])
    L = logP[:, idx]
    model = L[k] * (1 - w)[:, None] + L[k + 1] * w[:, None]  # (D, n)
    r_all = logp[idx][None, :] - model

    def solve(sel):
        r = r_all[:, sel]
        r = r - np.median(r, 1, keepdims=True)
        cost = np.abs(r).sum(1)
        i = int(np.argmin(cost))
        return float(deltas[i]), i == 0 or i == len(deltas) - 1
    d0, edge = solve(np.arange(len(idx)))
    rng = np.random.default_rng(7)
    b = [solve(rng.integers(0, len(idx), len(idx)))[0] for _ in range(boots)]
    return d0, float(np.std(b)), int(len(idx)), bool(edge)


def focus_offset(fit, position, logp, use, span=25.0):
    """delta (units) such that logp ~ curve(position - delta) + g (g: a common log gain), Huber; with a
    bootstrap error over tiles. `use` selects tiles."""
    deltas = np.arange(-span, span + 1e-9, 0.05)
    idx = np.nonzero(use & np.isfinite(logp))[0]

    def solve(sel):
        best = (np.inf, 0.0)
        for dlt in deltas:
            r = logp[sel] - curve_at(fit, position - dlt)[sel]
            r = r - np.median(r)
            s = 1.4826 * np.median(np.abs(r)) + 1e-6
            h = np.where(np.abs(r) < 1.5 * s, 0.5 * r ** 2, 1.5 * s * (np.abs(r) - 0.75 * s)).sum()
            if h < best[0]:
                best = (h, dlt)
        return best[1]
    d0 = solve(idx)
    rng = np.random.default_rng(7)
    boots = [solve(idx[rng.integers(0, len(idx), len(idx))]) for _ in range(40)]
    return float(d0), float(np.std(boots)), int(len(idx))


# ---------------------------------------------------------------- hot photosites (hot-sites.py)
def excess(cfa):
    e = np.empty_like(cfa)
    for y in (0, 1):
        for x in (0, 1):
            p = cfa[y::2, x::2]
            e[y::2, x::2] = p - ndimage.uniform_filter(p, 9, mode='nearest')
    return e * 81 / 80


def ground_mask(cfa, share=3.0):
    """The unlit ground: the darkest `share` percent of the frame by a 65 px mean, shrunk by 20 px. The
    butterfly fills most of the frame (the render log: subject 89 %, background 5 %), so the survey's
    darkest quarter would take in dim subject; a few percent is the ground alone."""
    smooth = ndimage.uniform_filter(cfa, 65, mode='nearest')
    return ndimage.binary_erosion(smooth < np.percentile(smooth, share), iterations=20)


def isolated(e, factor=4.0):
    """A photosite whose excess is `factor` times the largest of its four nearest same-colour
    neighbours' (a hot photosite is one site; texture and edges are not)."""
    nb = np.maximum.reduce([np.roll(e, 2, 0), np.roll(e, -2, 0), np.roll(e, 2, 1), np.roll(e, -2, 1)])
    return e > factor * np.maximum(nb, 0.5)
