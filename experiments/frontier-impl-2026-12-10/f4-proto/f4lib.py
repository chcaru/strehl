"""Lane f4-proto: shared pieces. The two-layer analysis, the continuity counter, the front-layer rule and the
display transform, all on registered crop stacks written by crops.py.

Conventions. Planes are 1-based plane numbers; a higher plane is nearer the lens on both subjects (bfly8: the
census lane, census.md 4.3; harl: the elytra's top reads planes 110 to 118 and the legs beside the body 67 to
100 in the render's depth map). All arithmetic is float32/float64 on linear values; every spatial filter is
applied to one 2-D plane at a time.
"""
import pathlib

import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

ROOT = pathlib.Path('C:/strehl-scratch/impl/f4-proto')
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def g2(a, s):
    """Gaussian filter of a 2-D plane (explicitly 2-D)."""
    assert a.ndim == 2
    return ndi.gaussian_filter(a, s)


def band(a):
    return g2(a, 0.8) - g2(a, 2.0)


def load(tag, name):
    z = np.load(ROOT / 'stacks' / ('%s-%s.npz' % (tag, name)))
    d = {k: z[k] for k in z.files}
    planes, rgb, master, depth = d['planes'], d['rgb'], d['master'], d['depth']
    # 3x3 camera -> master colour fit on the nearest-depth composite (extract.py's method), unclipped pixels
    near = np.clip(np.rint(depth).astype(int) + 1, planes[0], planes[-1]) - planes[0]
    sel = np.take_along_axis(rgb, near[None, :, :, None], axis=0)[0]
    ok = ~np.take_along_axis(d['clip'], near[None], axis=0)[0]
    A = sel[ok].reshape(-1, 3).astype(np.float64)
    B = master[ok].reshape(-1, 3).astype(np.float64)
    M, *_ = np.linalg.lstsq(A, B, rcond=None)
    d['colour'] = M.T.astype(np.float32)
    d['P'] = np.einsum('nyxc,dc->nyxd', rgb, d['colour']).astype(np.float32)
    err = sel[ok] @ d['colour'].T - master[ok]
    d['colour_resid'] = float(np.sqrt((err ** 2).mean()) / np.sqrt((master[ok] ** 2).mean()))
    d['lum'] = (d['P'] @ LUMA).astype(np.float32)
    d['mlum'] = (master @ LUMA).astype(np.float32)
    return d


def two_layer(lum, sep=6, frac=0.25, floor_mult=6.0):
    """The census lane's two-layer analysis (census/twolayer.py) with a valley added (fold.md F1's one
    definition): per pixel and plane the energy of the luminance band 0.8..2 px, smoothed 1.5 px, minus that
    plane's 20th percentile; smoothed 1 plane along focus; the strongest maximum k1 and the best maximum k2
    at least `sep` planes away with a valley between (the minimum between them below 0.8 of the weaker),
    at least `frac` of the strongest and above `floor_mult` times the median floor."""
    bp = np.stack([band(l) for l in lum])
    E = np.stack([g2(b * b, 1.5) for b in bp])
    floor = np.percentile(E, 20, axis=(1, 2))
    E = np.clip(E - floor[:, None, None], 0, None)
    Es = ndi.gaussian_filter1d(E, 1.0, axis=0)
    n = len(lum)
    ismax = np.zeros_like(Es, bool)
    ismax[1:-1] = (Es[1:-1] >= Es[:-2]) & (Es[1:-1] > Es[2:])
    top = Es.max(axis=0)
    k1 = Es.argmax(axis=0)
    idx = np.arange(n)[:, None, None]
    cand = np.where(ismax & (np.abs(idx - k1[None]) >= sep), Es, 0)
    k2 = cand.argmax(axis=0)
    e2 = cand.max(axis=0)
    lo, hi = np.minimum(k1, k2), np.maximum(k1, k2)
    between = (idx > lo[None]) & (idx < hi[None])
    valley = np.where(between, Es, np.inf).min(axis=0)
    two = (e2 >= frac * top) & (e2 > floor_mult * np.median(floor)) & (valley < 0.8 * e2)
    front = np.where(two, hi, k1)
    back = np.where(two, lo, k1)
    return dict(bp=bp, E=Es, two=two, front=front, back=back, k1=k1, k2=k2, top=top, e2=e2, floor=floor)


def gather(stack, k):
    """stack (n, h, w[, c]) at per-pixel index k (h, w)."""
    if stack.ndim == 4:
        return np.take_along_axis(stack, k[None, :, :, None], axis=0)[0]
    return np.take_along_axis(stack, k[None], axis=0)[0]


def local_corr(a, b, s=2.0):
    """Gaussian-windowed correlation (no mean removal: band-passed inputs) and regression slope of a on b."""
    ab, aa, bb = g2(a * b, s), g2(a * a, s), g2(b * b, s)
    return ab / np.sqrt(aa * bb + 1e-20), ab / (bb + 1e-20)


def follow(mlum, lum, tl, s=2.0):
    """Which layer the master's fine band follows on two-layer pixels: correlation with the front plane's band
    and with the back plane's, and the slope of the master's band on the front's."""
    mb = band(mlum)
    fb = gather(tl['bp'], tl['front'])
    bb = gather(tl['bp'], tl['back'])
    cf, slope = local_corr(mb, fb, s)
    cb, _ = local_corr(mb, bb, s)
    return cf, cb, slope


def front_mask(tl, min_px=12):
    """Two-layered pixels whose nearer layer is a real feature, opened of specks: the front layer's area."""
    m = tl['two'].copy()
    m = ndi.binary_opening(m, np.ones((2, 2), bool))
    lab, n = ndi.label(m, np.ones((3, 3), bool))
    if n:
        sizes = ndi.sum(m, lab, np.arange(1, n + 1))
        m = np.isin(lab, 1 + np.flatnonzero(sizes >= min_px))
    return m


def segments(mask, min_len=15):
    """Skeleton of the front area split at branch points into segments of at least min_len px."""
    sk = skeletonize(mask)
    nb = ndi.convolve(sk.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant') - 1
    branch = sk & (nb >= 3)
    seg = sk & ~ndi.binary_dilation(branch, np.ones((3, 3), bool))
    lab, n = ndi.label(seg, np.ones((3, 3), bool))
    keep = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if sl is None:
            continue
        if (lab[sl] == i).sum() >= min_len:
            keep.append(i)
    return lab, keep


def count_breaks(lab, keep, cf, cb, corr_ok=0.6, margin=0.1, gap_px=5):
    """The continuity counter. Per skeleton pixel: F when the master's band correlates with the front plane's
    by `corr_ok` or more; B when it correlates with the back plane's by `margin` more than with the front's and
    not F. A segment is BROKEN when a connected run of at least `gap_px` non-F skeleton pixels, most of them B,
    lies in it and it also has at least `gap_px` F pixels (pieces on either side of a gap or one piece and a
    gap); MISSING when under 20 % of it is F and most of the rest is B (the hair drawn see-through).
    -> dict of counts and per-segment records."""
    F = cf >= corr_ok
    B = (~F) & (cb > cf + margin)
    out = {'segments': 0, 'broken': 0, 'missing': 0, 'px': 0, 'px_F': 0, 'px_B': 0, 'records': []}
    for i in keep:
        s = lab == i
        n = int(s.sum())
        nf, nb = int((s & F).sum()), int((s & B).sum())
        gaps, gl = 0, 0
        g, ng = ndi.label(s & ~F, np.ones((3, 3), bool))
        for j in range(1, ng + 1):
            gj = g == j
            L = int(gj.sum())
            if L >= gap_px and (gj & B).sum() * 2 > L:
                gaps += 1
                gl = max(gl, L)
        broken = gaps > 0 and nf >= gap_px
        missing = nf < 0.2 * n and nb * 2 > (n - nf)
        out['segments'] += 1
        out['broken'] += int(broken)
        out['missing'] += int(missing)
        out['px'] += n
        out['px_F'] += nf
        out['px_B'] += nb
        ys, xs = np.nonzero(s)
        out['records'].append({'id': int(i), 'len': n, 'F': nf, 'B': nb, 'gaps': gaps, 'longest_gap': gl,
                               'broken': bool(broken), 'missing': bool(missing),
                               'cy': int(ys.mean()), 'cx': int(xs.mean())})
    return out


def lut_fit(master, result, bins=4096):
    """Per channel, the photograph's sRGB value (uint16) as a monotone function of the master's linear value,
    fitted over a crop by binned medians on a log scale. -> function linear (h, w, 3) -> display uint16-scale
    float, and the fit's rms residual in 8-bit steps over the crop."""
    fs = []
    for c in range(3):
        x = master[..., c].ravel().astype(np.float64)
        y = result[..., c].ravel().astype(np.float64)
        lo = max(np.percentile(x, 0.01), 1e-6)
        edges = np.geomspace(lo, max(x.max(), lo * 10), 200)
        idx = np.digitize(x, edges)
        cx, cy = [], []
        for b in np.unique(idx):
            sel = idx == b
            if sel.sum() >= 5:
                cx.append(np.median(x[sel]))
                cy.append(np.median(y[sel]))
        cx, cy = np.array(cx), np.maximum.accumulate(np.array(cy))
        fs.append((cx, cy))

    def f(lin):
        out = np.empty(lin.shape, np.float64)
        for c in range(3):
            out[..., c] = np.interp(lin[..., c], fs[c][0], fs[c][1])
        return out
    resid = float(np.sqrt(((f(master) - result) ** 2).mean()) / 257.0)
    return f, resid
