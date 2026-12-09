"""The audit's shared unit: contrast power of the green signal per band, per 256 px tile.

Written by the capture lane (audit-capture-2026-12-08) for the capture, merge and finish lanes.
Import it (``sys.path.insert(0, <this folder>)``; ``import bands``) rather than re-implementing, so
that "the best the frames hold" and "what the master holds" are the same quantity.

Definition
----------
* **Tiles.** 256 x 256 photosites of the active area (9504 x 6336 on the A7CR), tile (j, i) covers
  rows 256 j .. 256 j + 255 and columns 256 i .. 256 i + 255, in the coordinates of the frame it is
  measured on (37 x 24 tiles; the last 32 columns and 192 rows are not tiled). A frame's tile and
  the master's tile at the same index see the same subject patch to within the breathing and drift
  between them (a few px at the edge, against 256).
* **Bands**, radial spatial frequency in cycles per photosite (cy/px): B1 0.06-0.15, B2 0.15-0.30,
  B3 0.30-0.50. Frequencies within 1.5 bins of either axis are left out (row/column banding is
  common to both greens). A fine profile of 0.02 cy/px rings from 0.02 to 0.50 is kept beside them.
* **Contrast power** of an image in a band: tile mean removed, Hann window, the power spectrum summed
  over the band, divided by the window's energy, the number of samples and the tile mean squared. It
  is the variance of (image / mean) carried by that band (Parseval), so it does not change with
  exposure or gain, and the lattice and pair estimators agree on it below 0.25 cy/px.
* **Signal and noise.** With two images of the same scene whose noise is independent (the two green
  lattices of one RAW, or the two greens of an assembled four-shot group), the real cross-spectrum
  estimates the signal power without the noise; the mean auto-spectrum minus it is the noise power.
  A single image (a master) has only its auto-spectrum: signal + noise. Compare a master's auto power
  with a frame's cross (signal) and auto (signal + noise) power at the same tile and band.
* **Greens only.** Colour channels are not measured here.

Two estimators
--------------
``pair_powers(a, b)`` takes two full-resolution green images of the same sites (a four-shot group's
green-from-G1 and green-from-G2 members, see ``assemble_greens``) and gives all three bands.
``lattice_powers(g1, g2, delta)`` takes the two half-resolution green lattices of one RAW, de-phased by
their half-photosite diagonal offset: B1 and B2 only up to 0.25 cy/px (a lattice's Nyquist); detail
above 0.25 folds back, partly negative after the de-phasing.

What fools it: (1) clipped or nearly clipped glints put the same broadband power into both images
(leave out tiles whose max reaches ``GLINT_FRACTION`` of the clip, or mask them softly); (2) members of
a four-shot group that are misregistered lose cross power at fine bands (that is a real loss of the
group, but it is not blur); (3) the cross power is noisy per tile; medians over tiles and fits over
planes are the quantities to compare, never a per-tile maximum over planes (a selector, biased up).
"""
import numpy as np

T = 256
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
BAND_NAMES = ('B1', 'B2', 'B3')
PROFILE_EDGES = np.round(np.arange(0.02, 0.5001, 0.02), 4)
GLINT_FRACTION = 0.5          # of the container clip above black: a tile reaching it is "glint/clip"
ACTIVE = (20, 32, 6336, 9504)  # A7CR visible-buffer crop: top, left, height, width


def _grids(n, d=1.0):
    f = np.fft.fftfreq(n, d)
    fy = f[:, None]
    fx = f[None, :]
    return fy, fx


_cache = {}


def _setup(n, d):
    key = (n, d)
    if key in _cache:
        return _cache[key]
    fy, fx = _grids(n, d)            # cycles per photosite when d is the sample pitch in photosites
    fr = np.hypot(fy, fx)
    bins = 1.0 / (n * d)
    axis = (np.abs(fy) < 1.5 * bins) | (np.abs(fx) < 1.5 * bins)
    band = np.full(fr.shape, -1, int)
    for k, (lo, hi) in enumerate(BANDS):
        band[(fr >= lo) & (fr < hi) & ~axis] = k
    prof = np.digitize(fr, PROFILE_EDGES) - 1
    prof[(fr < PROFILE_EDGES[0]) | (fr >= PROFILE_EDGES[-1]) | axis] = -1
    vert = np.abs(fy) > np.abs(fx)    # detail that varies along y (rows): what vertical motion blurs
    hann = np.outer(np.hanning(n), np.hanning(n)).astype(np.float32)
    out = dict(fy=fy, fx=fx, band=band, prof=prof, vert=vert, hann=hann, wE=float((hann ** 2).sum()))
    _cache[key] = out
    return out


def _sum_by(lbl, vals, k):
    flat = lbl.ravel()
    ok = flat >= 0
    out = np.zeros((vals.shape[0], k))
    for t in range(vals.shape[0]):
        out[t] = np.bincount(flat[ok], vals[t].ravel()[ok], minlength=k)[:k]
    return out


def _powers(A, B, n, d, phase=None):
    """A, B: (rows, cols) images; tiles of n samples of pitch d photosites."""
    s = _setup(n, d)
    ny, nx = A.shape[0] // n, A.shape[1] // n
    nb, npf = len(BANDS), len(PROFILE_EDGES) - 1
    res = {k: np.zeros((ny, nx, nb)) for k in ('cross', 'auto', 'cross_v', 'cross_h', 'auto_v', 'auto_h')}
    res.update(prof_cross=np.zeros((ny, nx, npf)), prof_auto=np.zeros((ny, nx, npf)),
               level=np.zeros((ny, nx)), peak=np.zeros((ny, nx)))
    bv = np.where(s['vert'], s['band'], -1)
    bh = np.where(~s['vert'], s['band'], -1)
    for j in range(ny):
        a = A[j * n:(j + 1) * n, :nx * n].reshape(n, nx, n).transpose(1, 0, 2).astype(np.float64)
        b = B[j * n:(j + 1) * n, :nx * n].reshape(n, nx, n).transpose(1, 0, 2).astype(np.float64)
        m = 0.5 * (a.mean((1, 2)) + b.mean((1, 2)))
        res['level'][j] = m
        res['peak'][j] = np.maximum(a.max((1, 2)), b.max((1, 2)))
        fa = np.fft.fft2((a - m[:, None, None]) * s['hann'])
        fb = np.fft.fft2((b - m[:, None, None]) * s['hann'])
        c = fa * np.conj(fb)
        if phase is not None:
            c = c * phase
        c = c.real
        p = 0.5 * (np.abs(fa) ** 2 + np.abs(fb) ** 2)
        norm = s['wE'] * n * n * np.maximum(m, 1e-3) ** 2
        res['cross'][j] = _sum_by(s['band'], c, nb) / norm[:, None]
        res['auto'][j] = _sum_by(s['band'], p, nb) / norm[:, None]
        res['cross_v'][j] = _sum_by(bv, c, nb) / norm[:, None]
        res['cross_h'][j] = _sum_by(bh, c, nb) / norm[:, None]
        res['auto_v'][j] = _sum_by(bv, p, nb) / norm[:, None]
        res['auto_h'][j] = _sum_by(bh, p, nb) / norm[:, None]
        res['prof_cross'][j] = _sum_by(s['prof'], c, npf) / norm[:, None]
        res['prof_auto'][j] = _sum_by(s['prof'], p, npf) / norm[:, None]
    return res


def pair_powers(a, b):
    """Two full-resolution images of the same sites -> per-tile powers (see the module doc)."""
    return _powers(a, b, T, 1.0)


def lattice_powers(g1, g2, delta):
    """Two half-resolution green lattices of one RAW; delta = (dy, dx) of g2's sites against g1's in
    lattice samples (+-0.5). Bands are still in cycles per photosite; B3 is above the lattice Nyquist
    and reads only aliases (ignore it)."""
    n = T // 2
    s = _setup(n, 2.0)
    # fy is in cycles per photosite; the offset in photosites is 2 * delta
    phase = np.exp(2j * np.pi * (s['fy'] * 2.0 * delta[0] + s['fx'] * 2.0 * delta[1]))
    return _powers(g1, g2, n, 2.0, phase)


def assemble_greens(cfas, offsets, pattern):
    """Four members of a pixel-shift group -> two full-resolution green images of the same sites.

    cfas: four (H, W) float arrays (active area, black removed). offsets: per member the integer
    (sy, sx) such that member m's photosite q sees the subject point that member 0's photosite
    q + (sy, sx) sees. pattern: the 2x2 colour pattern of the active area's origin with entries
    'R', 'G1', 'G2', 'B'. Returns (green_a, green_b, source_a, source_b) cropped by 2 px on every side;
    green_a at each site comes from the member whose photosite there is G1, green_b from the G2 one.
    """
    H, W = cfas[0].shape
    m = 2
    ga = np.zeros((H - 2 * m, W - 2 * m), np.float32)
    gb = np.zeros_like(ga)
    sa = np.full(ga.shape, -1, np.int8)
    sb = np.full(ga.shape, -1, np.int8)
    yy = np.arange(m, H - m)[:, None]
    xx = np.arange(m, W - m)[None, :]
    for k, (cfa, (sy, sx)) in enumerate(zip(cfas, offsets)):
        # site p of member 0 is seen at q = p - s by member k
        qy, qx = yy - sy, xx - sx
        sub = cfa[m - sy:H - m - sy, m - sx:W - m - sx]
        py, px = (qy % 2), (qx % 2)
        is_g1 = np.zeros(ga.shape, bool)
        is_g2 = np.zeros(ga.shape, bool)
        for y in (0, 1):
            for x in (0, 1):
                sel = (py == y) & (px == x)
                if pattern[y][x] == 'G1':
                    is_g1 |= sel
                elif pattern[y][x] == 'G2':
                    is_g2 |= sel
        ga[is_g1] = sub[is_g1]
        gb[is_g2] = sub[is_g2]
        sa[is_g1] = k
        sb[is_g2] = k
    if (sa < 0).any() or (sb < 0).any():
        raise ValueError('offsets do not cover every site with one G1 and one G2 member')
    return ga, gb, sa, sb


def summarise(res, keys=('cross', 'auto')):
    return {k: res[k] for k in keys}
