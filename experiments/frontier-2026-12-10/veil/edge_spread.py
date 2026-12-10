"""Veil lane: how far the lit body's light reaches onto the black ground beside an in-focus silhouette.

  python edge_spread.py <fullres dir> <plane> <out.npz> [--colour 1]

The test that does not involve glints: the edge-spread function of an opaque lit body against the
ground. Along the subject's silhouette (contour of the smoothed green at a threshold between the
ground and the body), profiles are read along the outward normal from 16 px inside to 80 px
outside. A contour point is kept when
  - the edge is in focus there: the 20-80 % rise of its profile is at most RISE px;
  - the outside is open ground: nothing above the threshold within 100 px along the normal and
    within +-12 px across it;
  - no bright source (over GLINT x the inside level) lies within 40 px inside.
Each profile is divided by its inside level (median of 4-12 px inside) after the far ground (median
of 60-80 px outside) is subtracted from both. Output: the kept profiles; printed: the median and
mean profile at set distances, by rise class (the defocus control: soft edges must read wider).
"""
import argparse
import pathlib

import numpy as np
from scipy import ndimage as ndi
from skimage import measure

RISE = 3.0
GLINT = 8.0
INSIDE, OUTSIDE = 16, 80

ap = argparse.ArgumentParser()
ap.add_argument('dir')
ap.add_argument('plane', type=int)
ap.add_argument('out')
ap.add_argument('--colour', type=int, default=1)
ap.add_argument('--step', type=int, default=6)
ap.add_argument('--halo', type=float, nargs=2, default=None, help='plant: kappa and disc radius px; picture -> (picture + kappa * disc * picture) / (1 + kappa)')
a = ap.parse_args()
d = pathlib.Path(a.dir)
base = np.load(d / ('f%03d-base.npy' % a.plane))
hdr = np.load(d / ('f%03d-hdr.npy' % a.plane), mmap_mode='r')
if a.halo:
    from scipy.signal import fftconvolve
    kappa, R = a.halo
    yy, xx = np.mgrid[-int(R) - 1:int(R) + 2, -int(R) - 1:int(R) + 2]
    disc = (np.hypot(yy, xx) <= R).astype(np.float32)
    disc /= disc.sum()
    for c in range(3):
        base[c] = (base[c] + kappa * fftconvolve(base[c], disc, mode='same')) / (1 + kappa)
    print('planted halo kappa %.2f radius %.0f px' % (kappa, R))
g = base[1]
sm = ndi.gaussian_filter(g, 1.5)
floor = np.percentile(sm[::8, ::8], 5)
thr = 4.0 * floor
mask = sm > thr
# drop specks: keep components over 20000 px
lab, n = ndi.label(mask)
sizes = ndi.sum(mask, lab, np.arange(1, n + 1))
keep = np.zeros(n + 1, bool)
keep[1:] = sizes > 20000
mask = keep[lab]
print('plane', a.plane, 'ground floor %.1f DN, threshold %.1f DN, subject share %.3f' % (floor, thr, mask.mean()))
contours = measure.find_contours(ndi.gaussian_filter(mask.astype(np.float32), 2.0), 0.5)
t = np.arange(-INSIDE, OUTSIDE + 1, 0.5)
profs, meta = [], []
H, W = g.shape
chan = base[a.colour]
peakmap = ndi.maximum_filter(np.asarray(hdr[1][::4, ::4]), size=5)   # quarter-res HDR peak for the glint test
for c in contours:
    if len(c) < 400:
        continue
    # tangent from a smoothed contour
    cs = ndi.gaussian_filter1d(c, 6.0, axis=0, mode='wrap')
    tan = np.gradient(cs, axis=0)
    tan /= np.maximum(np.hypot(tan[:, 0], tan[:, 1])[:, None], 1e-9)
    nor = np.stack([tan[:, 1], -tan[:, 0]], 1)        # one of the two normals
    for i in range(0, len(c), a.step):
        p, nn = cs[i], nor[i]
        # orient the normal outward: toward lower smoothed level
        p_in = p - 6 * nn
        p_out = p + 6 * nn
        if not (10 < p_in[0] < H - 10 and 10 < p_in[1] < W - 10 and 10 < p_out[0] < H - 10 and 10 < p_out[1] < W - 10):
            continue
        if sm[int(p_in[0]), int(p_in[1])] < sm[int(p_out[0]), int(p_out[1])]:
            nn = -nn
        far = p + (OUTSIDE + 25) * nn
        if not (15 < far[0] < H - 15 and 15 < far[1] < W - 15):
            continue
        # open ground outside: mask clear along the normal (from 5 px out) and +-12 px across
        tt = np.arange(5, OUTSIDE + 22, 3.0)
        clear = True
        for lat in (-12, 0, 12):
            q = p[None, :] + tt[:, None] * nn[None, :] + lat * tan[i][None, :]
            qi = np.round(q).astype(int)
            if (qi[:, 0] < 0).any() or (qi[:, 0] >= H).any() or (qi[:, 1] < 0).any() or (qi[:, 1] >= W).any() or mask[qi[:, 0], qi[:, 1]].any():
                clear = False
                break
        if not clear:
            continue
        coords = p[:, None] + t[None, :] * nn[:, None]
        prof = np.zeros(len(t), np.float32)
        # average 9 parallel lines +-4 px across the normal (noise), bilinear
        for lat in range(-4, 5):
            cc = coords + lat * tan[i][:, None]
            prof += ndi.map_coordinates(chan, cc, order=1, mode='nearest')
        prof /= 9.0
        ground = np.median(prof[(t >= 60) & (t <= 80)])
        inside = np.median(prof[(t >= -12) & (t <= -4)]) - ground
        if inside < 8 * floor:
            continue
        nrm = (prof - ground) / inside
        # 20-80 % rise distance around the edge, on a lightly smoothed profile
        ns = ndi.gaussian_filter1d(nrm, 1.0)
        seg = (t > -8) & (t < 8)
        ts, vs = t[seg], ns[seg]
        try:
            x80 = ts[np.nonzero(vs < 0.8)[0][0]]
            x20 = ts[np.nonzero(vs < 0.2)[0][0]]
        except IndexError:
            continue
        rise = float(x20 - x80)
        # bright sources within 40 px inside
        py, px = int(p[0] - 20 * nn[0]) // 4, int(p[1] - 20 * nn[1]) // 4
        loc = peakmap[max(0, py - 10):py + 11, max(0, px - 10):px + 11]
        glint = float(loc.max() / max(inside + ground, 1.0)) if loc.size else 0.0
        profs.append(nrm)
        meta.append((p[0], p[1], rise, inside, ground, glint, x20))
profs = np.array(profs)
meta = np.array(meta)
np.savez_compressed(a.out, t=t, profs=profs, meta=meta)
print('profiles kept', len(profs))
if len(profs):
    for name, sel in (('sharp, rise <= %.1f, no glint' % RISE, (meta[:, 2] <= RISE) & (meta[:, 5] < GLINT)),
                      ('sharp, with a glint inside', (meta[:, 2] <= RISE) & (meta[:, 5] >= GLINT)),
                      ('soft, rise 5-10, no glint', (meta[:, 2] > 5) & (meta[:, 2] <= 10) & (meta[:, 5] < GLINT))):
        if sel.sum() < 5:
            print(name, 'n', int(sel.sum()))
            continue
        # distances measured from each profile's own 20 % point
        rows = []
        for dd in (2, 3, 5, 7, 10, 14, 20, 28, 40):
            vals = []
            for pr, m in zip(profs[sel], meta[sel]):
                j = np.argmin(np.abs(t - (m[6] + dd)))
                vals.append(pr[j])
            rows.append((dd, np.median(vals), np.mean(vals)))
        print('%s: n %d, inside level median %.0f DN; ground beyond the 20 %% point, fraction of the inside level (median / mean):' % (name, sel.sum(), np.median(meta[sel, 3])))
        print('   ' + '  '.join('%d px: %.4f / %.4f' % r for r in rows))
