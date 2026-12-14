"""Lane f4-proto: hairs found as thin in-focus ridges in the planes, and the continuity counter on them.

The survey's first counter (two-peak blobs, survey.py) flagged noise in dark gaps and glints on scales as
"hairs" (looked at: bfly8 n06 and n08, see the record), so the counter here starts from the hair:

1. Ridge strength per plane: the Hessian of the plane's luminance at sigma 1.0 px; bright ridge -lambda_min,
   dark ridge +lambda_max, the larger kept (2-D per plane).
2. Per pixel the plane kr where the ridge is strongest (1-plane smoothing along focus). A pixel is a HAIR
   pixel when that ridge is in focus (its strength at kr is at least twice the strength 6 planes either side)
   and strong (above `thr` times the crop's median of the strongest ridge, default 1.5; 4 missed the census
   exhibit hair, whose ridge is 2 to 3.4 times the median of that hair-dense crop). The hair mask is
   thinned to a skeleton (not split: hairs cross each other, and splitting at branch points removed exactly
   the exhibit's crossing); only connected pieces of at least 20 px spanning at least 15 px are kept.
3. Behind it: the fine-band energy (f4lib.two_layer's E) pooled over a 4 px Gaussian around the pixel
   (at the hair's own pixels the hair hides the layer behind: on the census exhibit every hair pixel's own
   curve had one peak); jb is the strongest local maximum at
   least `sep` = 6 planes farther than kr with a valley between (the minimum strictly between below 0.8 of
   it), so a separate layer and not the hair's own defocus tail (the first version took the strongest plane
   6 or more planes back, which on the fringe was the hair itself blurred: its planted breaks were found 0
   times in 4). A hair pixel CROSSES detail when that layer's energy is at least a quarter of the energy at
   kr (the census lane's quarter).
4. Follow test (f4lib.local_corr, sigma 2 px window on the band 0.8..2 px): cf with plane kr, cb with plane jb,
   and the slope of the master's band on plane kr's. s_ref: the crop's median slope over hair pixels with
   cf >= 0.8 (how strongly today's master draws a hair it follows; it carries the restoration's gain).
   WHOLE (F): cf >= 0.6 (the specification's continuity line) and slope >= 0.6 s_ref.
   LOST: a crossing skeleton pixel that is not F and either follows the back (cb > cf + 0.1) or is faded
   (slope < 0.6 s_ref: the hair drawn at under 0.6 of its contrast, thinned or see-through).
5. A BREAK is a connected cluster (8-neighbour, bridged over 1 px) of at least 5 LOST skeleton pixels. The
   denominator: crossings, the connected clusters of at least 5 crossing skeleton pixels. (On the census
   exhibit the hair keeps cf 0.9 to 0.99 and slope 0.88 to 0.99 away from the crossing and drops to cf 0.51
   to 0.64, slope 0.45 to 0.58 over about 16 px where it crosses the tuft.)
"""
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

import f4lib as L


def ridge(l, s=1.0):
    assert l.ndim == 2
    hxx = ndi.gaussian_filter(l, s, order=(0, 2))
    hyy = ndi.gaussian_filter(l, s, order=(2, 0))
    hxy = ndi.gaussian_filter(l, s, order=(1, 1))
    tr, det = hxx + hyy, hxx * hyy - hxy * hxy
    disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
    lmin, lmax = tr / 2 - disc, tr / 2 + disc
    bright, dark = np.maximum(-lmin, 0), np.maximum(lmax, 0)
    return np.maximum(bright, dark) * s * s, bright >= dark


def analyse(d, tl=None, thr=1.5, sep=6, master_lum=None):
    lum = d['lum']
    n = len(lum)
    R = np.empty_like(lum)
    pol = np.empty(lum.shape, bool)
    for k in range(n):
        R[k], pol[k] = ridge(lum[k])
    Rs = ndi.gaussian_filter1d(R, 1.0, axis=0)
    kr = Rs.argmax(axis=0)
    rmax = Rs.max(axis=0)
    lo = np.take_along_axis(Rs, np.clip(kr - 6, 0, n - 1)[None], 0)[0]
    hi = np.take_along_axis(Rs, np.clip(kr + 6, 0, n - 1)[None], 0)[0]
    focused = (rmax >= 2 * lo) & (rmax >= 2 * hi) & (kr >= 3) & (kr <= n - 4)
    strong = rmax >= thr * np.median(rmax)
    hair = focused & strong
    if tl is None:
        tl = L.two_layer(lum)
    # pooled over the hair's neighbourhood (sigma 4 px, 2-D per plane): at the hair's own pixels the hair's
    # energy hides the layer behind (looked at on the census exhibit: one peak at every hair pixel)
    E = np.stack([L.g2(e, 4.0) for e in tl['E']])
    idx = np.arange(n)[:, None, None]
    # a layer behind: a local maximum of the focus curve at least `sep` planes farther, with a valley between
    # it and kr (the minimum strictly between them below 0.8 of it)
    ismax = np.zeros_like(E, bool)
    ismax[1:-1] = (E[1:-1] >= E[:-2]) & (E[1:-1] > E[2:])
    masked = np.where(idx < kr[None], E, np.inf)
    rev = np.minimum.accumulate(masked[::-1], axis=0)[::-1]      # min over j..kr-1
    valley = np.concatenate([rev[1:], np.full((1,) + E.shape[1:], np.inf)], axis=0)   # min over j+1..kr-1
    ok = ismax & (idx <= (kr - sep)[None]) & (valley < 0.8 * E)
    behind = np.where(ok, E, -1)
    jb = behind.argmax(axis=0)
    eb = behind.max(axis=0)
    ef = np.take_along_axis(E, kr[None], 0)[0]
    crosses = hair & (eb >= 0.25 * np.maximum(ef, 1e-20)) & (eb > 0)
    ml = d['mlum'] if master_lum is None else master_lum
    mb = L.band(ml)
    fb = L.gather(tl['bp'], kr)
    bb = L.gather(tl['bp'], jb)
    cf, slope = L.local_corr(mb, fb)
    cb, _ = L.local_corr(mb, bb)
    return dict(R=Rs, kr=kr, rmax=rmax, hair=hair, crosses=crosses, jb=jb, eb=eb, ef=ef, cf=cf, cb=cb, slope=slope,
                tl=tl)


def skeleton(hair, min_px=20, min_extent=15):
    """Thinned hair mask; only connected pieces of at least `min_px` skeleton pixels spanning `min_extent` px
    (hairs are long: on the single-layer wing control, short scale edges and glints read as lost "hairs")."""
    sk = skeletonize(ndi.binary_closing(hair, np.ones((2, 2), bool)) | hair)
    lab, n = ndi.label(sk, np.ones((3, 3), bool))
    keep = np.zeros(n + 1, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if sl is None:
            continue
        m = lab[sl] == i
        ext = np.hypot(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start)
        keep[i] = m.sum() >= min_px and ext >= min_extent
    return keep[lab]


def breaks(a, sk, cf=None, cb=None, slope=None, s_ref=None, min_px=5):
    """-> dict: crossings, breaks, per-break records, s_ref, and the LOST mask."""
    cf = a['cf'] if cf is None else cf
    cb = a['cb'] if cb is None else cb
    slope = a['slope'] if slope is None else slope
    if s_ref is None:
        good = sk & (a['cf'] >= 0.8)
        s_ref = float(np.median(a['slope'][good])) if good.any() else 1.0
    F = (cf >= 0.6) & (slope >= 0.6 * s_ref)
    X = sk & a['crosses']
    lost = X & ~F & ((cb > cf + 0.1) | (slope < 0.6 * s_ref))
    st = np.ones((3, 3), bool)
    xl, nx = ndi.label(ndi.binary_dilation(X, st) & ndi.binary_dilation(sk, st), st)
    crossings = 0
    for i, sl in enumerate(ndi.find_objects(xl), 1):
        if sl is not None and ((xl[sl] == i) & X[sl]).sum() >= min_px:
            crossings += 1
    bl, nb = ndi.label(ndi.binary_dilation(lost, st) & ndi.binary_dilation(sk, st), st)
    recs = []
    for i, sl in enumerate(ndi.find_objects(bl), 1):
        if sl is None:
            continue
        m = (bl == i) & lost
        n = int(m.sum())
        if n < min_px:
            continue
        ys, xs = np.nonzero(m)
        recs.append({'px': n, 'cy': int(ys.mean()), 'cx': int(xs.mean()),
                     'kr': int(np.median(a['kr'][m])) , 'jb': int(np.median(a['jb'][m])),
                     'cf': float(np.median(cf[m])), 'cb': float(np.median(cb[m])),
                     'slope_rel': float(np.median(slope[m]) / s_ref)})
    recs.sort(key=lambda r: -r['px'])
    return {'crossing_px': int(X.sum()), 'crossing_F_px': int((X & F).sum()), 'lost_px': int(lost.sum()),
            'crossings': crossings, 'breaks': len(recs), 'records': recs, 's_ref': s_ref, 'lost': lost}
