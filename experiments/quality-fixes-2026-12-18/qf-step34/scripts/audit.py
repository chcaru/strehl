"""qf-step34: whole-frame detail audit of plane-subset arms against the full step-17 render.

    python -I audit.py <out prefix> <ref master dir> <depth.tif> <label>=<master dir>:<keep every k> ... [plants]

`plants` adds three arms made from the reference itself, the controls the audit must fail on:
  blur05   the reference blurred by a 0.5 px Gaussian everywhere (a uniform loss of fine detail);
  band     the reference blurred by 0.7 px only in 16 px cells whose sharpest plane lies 0.75 plane or more
           from the nearest step-34 plane (a planted focus banding, the defect the audit looks for);
  fool     blur05 plus white noise whose finest-band power on smooth cells matches the step-34 arm's measured
           rise (to show how the finest band alone can be fooled: noise refills it while detail is lost).

Measure (linear luma of each linear master, strips of 1024 rows with a 32 px margin, so memory stays small):
difference-of-Gaussian bands B0 (sigma 0.5/1 px), B1 (1/2), B2 (2/4); per 16 px cell the band power sum(B^2).
Powers, not correlations: the arms are aligned on their own, so a sub-pixel placement difference must not read
as a loss; the price is that noise adds power (the `fool` plant shows by how much).

Cells (from the reference): subject = level over 4 x the 10th percentile; detailed = subject, depth contrast > 0,
B1 power in the top 30 %; smooth = subject, B0 power in the lowest 30 %, level between the 25th and 75th
percentiles. Depth: the reference render's depth map (fractional plane index of the sharpest plane per 16 px
cell). For an arm keeping every k-th plane (k = 2 for step 34, 4 for step 68) the distance of a cell's sharpest
plane to the nearest kept plane, in step-17 planes, is |d - k * round(d / k)| (0 to k/2). Cells whose sharpest
plane is the slab's first or last (d < 0.5 or d > 62.5) are counted apart ("end": their focus may lie outside).

Reports per arm: power ratio arm / reference summed over detailed cells per band, split by the distance (on a
kept plane: under 0.25; midway: 0.75 or more for k = 2; for k = 4 also 1.75 or more), over smooth cells (noise),
and over 64 px tiles the distribution of the B1 ratio with the tiles below 0.8 listed (the whole-frame map is
saved as .npy and a PNG).
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

BANDS = [(0.5, 1.0), (1.0, 2.0), (2.0, 4.0)]
CELL = 16
TILE = 64
STRIP = 1024
MARGIN = 32

prefix, refdir, depthpath = sys.argv[1], sys.argv[2], sys.argv[3]
arms = []
plants = False
for a in sys.argv[4:]:
    if a == 'plants':
        plants = True
        continue
    lab, rest = a.split('=', 1)
    d, k = rest.rsplit(':', 1)
    arms.append((lab, d, int(k)))


def luma_mm(d):
    m = tifffile.memmap(d + '/master.tiff')
    return m


# AUDIT_CBRT=1: bands on the cube root of luma (compresses glints, closer to what the eye weighs); AUDIT_GLINT=v:
# cells holding any reference pixel with linear luma over v are left out of every class (the glitter scales'
# specular glints change brightness between arms and otherwise dominate a cell's power).
CBRT = os.environ.get('AUDIT_CBRT') == '1'
GLINT = float(os.environ.get('AUDIT_GLINT', '0') or 0)


def luma_lin(m, y0, y1):
    a = np.asarray(m[y0:y1], dtype=np.float32)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def luma(m, y0, y1):
    y = luma_lin(m, y0, y1)
    return np.cbrt(np.maximum(y, 0)) if CBRT else y


def cellsum(x):
    h, w = x.shape[0] // CELL, x.shape[1] // CELL
    return x[: h * CELL, : w * CELL].reshape(h, CELL, w, CELL).sum(axis=(1, 3))


dm = tifffile.imread(depthpath)
depth, contrast = dm[0].astype(np.float64), dm[1].astype(np.float64)
ref = luma_mm(refdir)
H, W = ref.shape[0], ref.shape[1]
hc, wc = H // CELL, W // CELL


def band_cells(get, extra=None):
    """Per-cell band powers and level for an image read strip by strip by get(y0, y1)."""
    P = np.zeros((3, hc, wc))
    L = np.zeros((hc, wc))
    for s0 in range(0, hc * CELL, STRIP):
        s1 = min(s0 + STRIP, hc * CELL)
        y0, y1 = max(0, s0 - MARGIN), min(H, s1 + MARGIN)
        x = get(y0, y1)
        if extra is not None:
            x = extra(x, y0, y1)
        g = [ndi.gaussian_filter(x, s) for s in (0.5, 1.0, 2.0, 4.0)]
        bands = [g[0] - g[1], g[1] - g[2], g[2] - g[3]]
        a, b = s0 - y0, s0 - y0 + (s1 - s0)
        r0, r1 = s0 // CELL, s1 // CELL
        for i in range(3):
            P[i, r0:r1] = cellsum(bands[i][a:b, : wc * CELL] ** 2)
        L[r0:r1] = cellsum(x[a:b, : wc * CELL]) / CELL ** 2
    return P, L


Pref, Lref = band_cells(lambda y0, y1: luma(ref, y0, y1))
glint = np.zeros((hc, wc), bool)
if GLINT > 0:
    for s0 in range(0, hc * CELL, STRIP):
        s1 = min(s0 + STRIP, hc * CELL)
        mx = luma_lin(ref, s0, s1)[:, : wc * CELL]
        glint[s0 // CELL:s1 // CELL] = mx.reshape(-1, CELL, wc, CELL).max(axis=(1, 3)) > GLINT
glint = ndi.binary_dilation(glint, iterations=1) if GLINT > 0 else glint
hh, ww = min(hc, depth.shape[0]), min(wc, depth.shape[1])
Pref, Lref, depth, contrast = Pref[:, :hh, :ww], Lref[:hh, :ww], depth[:hh, :ww], contrast[:hh, :ww]
glint = glint[:hh, :ww]
subj0 = Lref > 4 * np.percentile(Lref, 10)
subj = subj0 & ~glint
detailed = subj & (contrast > 0) & (Pref[1] > np.percentile(Pref[1][subj], 70))
smooth = subj & (Pref[0] < np.percentile(Pref[0][subj], 30)) & (Lref > np.percentile(Lref[subj], 25)) & (
    Lref < np.percentile(Lref[subj], 75))
DETAILED_REF, SMOOTH_REF = detailed, smooth
end = (depth < 0.5) | (depth > 62.5)
# The depth map fills cells it could not measure with one value (21.738 on night 11, about half the cells with
# contrast): those cells carry no plane of their own and are left out of the distance classes.
vals, counts = np.unique(depth[contrast > 0], return_counts=True)
fill = vals[np.argmax(counts)] if counts.max() > 1000 else np.nan
filled = depth == fill
lines = ['measure: %s luma; glint cells (any pixel over %s linear, dilated by one cell) left out: %d of %d subject cells' % (
    'cube-root' if CBRT else 'linear', GLINT or 'none', int((glint & subj0).sum()), int(subj0.sum()))]
lines += ['cell selection per arm: %s' % ('symmetric (detailed and smooth chosen on the mean of arm and reference powers)'
          if os.environ.get('AUDIT_SYMMETRIC', '1') == '1' else 'on the reference alone (biased: shown for the record)')]
lines += ['reference %s; cells %d x %d; subject %d; detailed %d (of them at a slab end %d); smooth %d' % (
    refdir, hh, ww, int(subj.sum()), int(detailed.sum()), int((detailed & end).sum()), int(smooth.sum()))]
lines.append('depth of detailed cells (plane index): p10 %.1f p50 %.1f p90 %.1f; detailed cells holding the depth '
             "map's fill value %.3f (left out of the distance classes): %d" % (
                 *np.percentile(depth[detailed], [10, 50, 90]), fill, int((detailed & filled).sum())))


def dist(k):
    return np.abs(depth - k * np.round(depth / k))


SYMMETRIC = os.environ.get('AUDIT_SYMMETRIC', '1') == '1'


def report(lab, P, k):
    out = []
    dk = dist(k)
    # Selecting cells on the reference's own power biases every independent arm low (the reference's noise peaks
    # regress); with AUDIT_SYMMETRIC (default) the detailed cells are chosen on the mean of the two powers.
    if SYMMETRIC:
        mean1 = (P[1] + Pref[1]) / 2
        detailed = subj & (contrast > 0) & (mean1 > np.percentile(mean1[subj], 70))
        mean0 = (P[0] + Pref[0]) / 2
        smooth = subj & (mean0 < np.percentile(mean0[subj], 30)) & (Lref > np.percentile(Lref[subj], 25)) & (
            Lref < np.percentile(Lref[subj], 75))
    else:
        detailed, smooth = DETAILED_REF, SMOOTH_REF
    inner = detailed & ~end & ~filled
    classes = [('all detailed', detailed), ('detailed, measured depth', inner),
               ('on a kept plane (<0.25)', inner & (dk < 0.25)), ('midway (>=0.75)', inner & (dk >= 0.75))]
    if k >= 4:
        classes.append(('farthest (>=1.75)', inner & (dk >= 1.75)))
    classes.append(('at a slab end', detailed & end))
    for name, m in classes:
        r = [P[i][m].sum() / Pref[i][m].sum() if m.any() else float('nan') for i in range(3)]
        out.append('  %-26s n %6d  power ratio B0 %.3f  B1 %.3f  B2 %.3f' % (name, int(m.sum()), r[0], r[1], r[2]))
    # by the reference depth map's peak contrast (how sharply the cell's best plane stands out): terciles
    cq = np.percentile(contrast[inner], [33.3, 66.7]) if inner.any() else [0, 0]
    for name, m in (('contrast low third', inner & (contrast < cq[0])),
                    ('contrast middle third', inner & (contrast >= cq[0]) & (contrast < cq[1])),
                    ('contrast top third', inner & (contrast >= cq[1]))):
        r = [P[i][m].sum() / Pref[i][m].sum() if m.any() else float('nan') for i in range(3)]
        out.append('  %-26s n %6d  power ratio B0 %.3f  B1 %.3f  B2 %.3f' % (name, int(m.sum()), r[0], r[1], r[2]))
    on = inner & (dk < 0.25)
    mid = inner & (dk >= 0.75)
    if on.any() and mid.any():
        d = [P[i][mid].sum() / Pref[i][mid].sum() - P[i][on].sum() / Pref[i][on].sum() for i in range(3)]
        out.append('  midway minus on-plane: B0 %+.3f  B1 %+.3f  B2 %+.3f' % tuple(d))
    sm = [P[i][smooth].sum() / Pref[i][smooth].sum() for i in range(3)]
    out.append('  smooth cells (noise)      n %6d  power ratio B0 %.3f  B1 %.3f  B2 %.3f' % (int(smooth.sum()), *sm))
    # 64 px tiles: B1 ratio over detailed cells in each tile (tiles with at least 4 detailed cells)
    f = TILE // CELL
    th, tw = hh // f, ww // f
    def tsum(x):
        return x[: th * f, : tw * f].reshape(th, f, tw, f).sum(axis=(1, 3))
    md = detailed.astype(float)
    num, den, cnt = tsum(P[1] * md), tsum(Pref[1] * md), tsum(md)
    ratio = np.where(cnt >= 4, num / np.maximum(den, 1e-30), np.nan)
    v = ratio[np.isfinite(ratio)]
    out.append('  64 px tiles with >= 4 detailed cells: %d; B1 ratio p1 %.3f p5 %.3f p50 %.3f p95 %.3f; under 0.8: %d; under 0.9: %d' % (
        v.size, *np.percentile(v, [1, 5, 50, 95]), int((v < 0.8).sum()), int((v < 0.9).sum())))
    worst = np.argsort(np.where(np.isfinite(ratio), ratio, 9).ravel())[:8]
    out.append('  lowest tiles (x, y, B1 ratio, median depth): ' + '; '.join(
        '(%d, %d) %.3f d%.1f' % (j % tw * TILE, j // tw * TILE, ratio.ravel()[j],
                                 np.median(depth[(j // tw) * f:(j // tw + 1) * f, (j % tw) * f:(j % tw + 1) * f]))
        for j in worst))
    np.save('%s-%s-tileratio-B1.npy' % (prefix, lab), ratio)
    # map: log2 ratio, -1 (half) red ... 0 grey ... +1 blue; no data dark
    lr = np.clip(np.log2(np.where(np.isfinite(ratio), ratio, 1.0)), -1, 1)
    rgb = np.zeros(ratio.shape + (3,), np.float32)
    g = 0.55
    rgb[..., 0] = np.where(lr < 0, g + (1 - g) * -lr, g * (1 - lr))
    rgb[..., 1] = g * (1 - np.abs(lr))
    rgb[..., 2] = np.where(lr > 0, g + (1 - g) * lr, g * (1 + lr))
    rgb[~np.isfinite(ratio)] = 0.08
    img = (rgb * 255).astype(np.uint8).repeat(4, 0).repeat(4, 1)
    Image.fromarray(img).save('%s-%s-tilemap-B1.png' % (prefix, lab))
    return out


for lab, d, k in arms:
    m = luma_mm(d)
    if m.shape[:2] != (H, W):
        lines.append('%s: size %s differs from the reference %s' % (lab, m.shape, (H, W)))
    P, L = band_cells(lambda y0, y1: luma(m, y0, y1))
    P = P[:, :hh, :ww]
    lines.append('%s (every %d planes, %s):' % (lab, k, d))
    lines += report(lab, P, k)
    if lab.startswith('s34'):
        s34_noise = P[0][smooth].sum() / Pref[0][smooth].sum()

if plants:
    lines.append('plants made from the reference:')
    P, _ = band_cells(lambda y0, y1: luma(ref, y0, y1), lambda x, y0, y1: ndi.gaussian_filter(x, 0.5))
    lines.append('blur05 (0.5 px everywhere):')
    lines += report('blur05', P[:, :hh, :ww], 2)
    far = (dist(2) >= 0.75) & ~end
    farpx = np.zeros((H, W), np.float32)
    farpx[: hh * CELL, : ww * CELL] = far.repeat(CELL, 0).repeat(CELL, 1)

    def band_plant(x, y0, y1):
        w = farpx[y0:y1, : x.shape[1]]
        return x * (1 - w) + ndi.gaussian_filter(x, 0.7) * w
    P, _ = band_cells(lambda y0, y1: luma(ref, y0, y1), band_plant)
    lines.append('band (0.7 px only where the sharpest plane is midway between step-34 planes):')
    lines += report('band', P[:, :hh, :ww], 2)
    # fool: blur05 + noise scaled so smooth-cell B0 power ratio matches the step-34 arm's (if measured)
    target = globals().get('s34_noise', 1.9)
    rng = np.random.default_rng(57)
    # noise std per pixel proportional to sqrt(level) (photon-like), scale found on smooth cells by one trial
    Pb, Lb = band_cells(lambda y0, y1: luma(ref, y0, y1), lambda x, y0, y1: ndi.gaussian_filter(x, 0.5))
    base = Pb[0][:hh, :ww][smooth].sum()
    unit, _ = band_cells(lambda y0, y1: np.zeros((y1 - y0, W), np.float32),
                         lambda x, y0, y1: rng.standard_normal(x.shape).astype(np.float32) * np.sqrt(
                             np.maximum(luma(ref, y0, y1), 0)))
    need = target * Pref[0][smooth].sum() - base
    scale = np.sqrt(max(need, 0) / unit[0][:hh, :ww][smooth].sum())
    rng = np.random.default_rng(57)
    P, _ = band_cells(lambda y0, y1: luma(ref, y0, y1), lambda x, y0, y1: ndi.gaussian_filter(x, 0.5) + scale * rng.standard_normal(
        x.shape).astype(np.float32) * np.sqrt(np.maximum(x, 0)))
    lines.append('fool (blur05 plus photon-like noise, scale %.4g, aimed at smooth B0 ratio %.2f):' % (scale, target))
    lines += report('fool', P[:, :hh, :ww], 2)

open(prefix + '.txt', 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
