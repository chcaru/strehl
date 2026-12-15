"""Review of the night 6 analysis: shared loading and the directional ratio (this review's own code).

Q of a frame against a reference set, at one scale k (0: sigma 1.0, 1: sigma 0.6), per green lattice:
  Q = sqrt((sum_t Eyy / sum_t Eyy_ref) / (sum_t Exx / sum_t Exx_ref)),
summed over super-tiles t (8 x 8 blocks = 128 lattice px) chosen on the reference alone, noise energy removed
(the block's own checker-filter variance times the filter's noise gain), then the geometric mean of G1 and G2.
Under 1: detail along y lost relative to x. The direction of a loss: the ratio R(theta) of directional energy
(frame over reference) for theta 0..165 by 15 degrees, fitted by a + b cos(2 (theta - theta0)); the loss direction
is theta0 + 90 when b > 0 ... reported as the direction along which detail is lost least-squares (theta of the
minimum of R), degrees from the image x axis (90 = detail varying along y, i.e. a smear along the columns).
"""
import json
import os
import pathlib

import numpy as np

M = pathlib.Path('C:/strehl-scratch/impl/review-night6/m')
GAIN = (0.03971619, 0.20969109)
BB = 256  # sites per block
ST = 8    # blocks per super-tile side
_c = {}


def frames(tag):
    ident = json.load(open(M / tag / 'ident.json'))
    out = []
    for k, v in ident.items():
        v = dict(v)
        v['key'] = k
        v['tag'] = tag
        v['t'] = v['t_member'] or v['t_buf']
        out.append(v)
    return sorted(out, key=lambda r: (r['t_buf'], r['member'] or 0))


def maps(fr, shift=(0, 0)):
    """Super-tile sums for one frame: dict lattice -> array (nty, ntx, 7): xx0 yy0 xy0 xx1 yy1 xy1 clip, noise
    removed. shift = (dy, dx) in blocks applied to the block grid before tiling (for cross-night registration)."""
    key = (fr['tag'], fr['key'], shift)
    if key in _c:
        return _c[key]
    d = np.load(M / fr['tag'] / (fr['key'] + '.npz'))
    out = {}
    for g in ('G1', 'G2'):
        nz = d[g + '_nz'].astype(np.float64)
        mu = np.maximum(d[g + '_mu'].astype(np.float64), 1.0)
        arrs = []
        for k in (0, 1):
            n = nz * GAIN[k] * BB
            arrs += [(d['%s_xx%d' % (g, k)] - n) / mu ** 2, (d['%s_yy%d' % (g, k)] - n) / mu ** 2,
                     d['%s_xy%d' % (g, k)] / mu ** 2]
        arrs.append(d[g + '_clip'].astype(np.float64))
        # selection aids (index 7..10): signal energy at scale 1 on each axis, its noise energy, the mean level
        n1 = nz * GAIN[1] * BB
        arrs += [d['%s_xx1' % g] - n1, d['%s_yy1' % g] - n1, n1, mu]
        a = np.stack(arrs, -1)
        dy, dx = shift
        a = a[max(dy, 0):, max(dx, 0):]
        h, w = a.shape[0] // ST * ST, a.shape[1] // ST * ST
        a = a[:h, :w].reshape(h // ST, ST, w // ST, ST, a.shape[-1]).sum(axis=(1, 3))
        out[g] = a
    _c[key] = out
    return out


def mean_maps(frs, shift=(0, 0)):
    ms = [maps(f, shift) for f in frs]
    return {g: np.mean([m[g] for m in ms], 0) for g in ('G1', 'G2')}


MODE = os.environ.get('RV_TILES', 'snr')       # 'snr' (default) or 'norm' (the first version, kept to show the choice)
NT = int(os.environ.get('RV_NT', '24'))


def choose(ref, k=1, n=None):
    """Super-tiles with the highest detail-to-noise ratio on both axes in the reference (signal energy at sigma 0.6
    over the noise energy), lit (mean level at least a tenth of the 95th percentile tile's), no clipped site.
    (A first version ranked by energy over mean squared; on the scarab's black ground that picked dark, noise-led
    tiles and missed a running furnace: the failing input caught it.)"""
    n = n or NT
    sc = None
    for g in ('G1', 'G2'):
        a = ref[g]
        if MODE == 'norm':
            s = np.minimum(a[..., 3 * k], a[..., 3 * k + 1])
            s = np.where(a[..., 6] > 0, -np.inf, s)
        else:
            s = np.minimum(a[..., 7], a[..., 8]) / np.maximum(a[..., 9], 1e-9)
            lit = a[..., 10] >= 0.1 * np.percentile(a[..., 10], 95)
            s = np.where((a[..., 6] > 0) | ~lit, -np.inf, s)
        sc = s if sc is None else np.minimum(sc, s)
    idx = np.argsort(-sc.ravel())[:n]
    return np.unravel_index(idx, sc.shape)


def q(m, ref, tiles, k=1):
    vals = []
    for g in ('G1', 'G2'):
        a, r = m[g][tiles], ref[g][tiles]
        y = a[:, 3 * k + 1].sum() / r[:, 3 * k + 1].sum()
        x = a[:, 3 * k].sum() / r[:, 3 * k].sum()
        vals.append(np.log(max(y, 1e-6) / max(x, 1e-6)) / 2)
    return float(np.exp(np.mean(vals)))


def level(m, ref, tiles, k=1):
    """Isotropic detail (xx + yy) over the reference's: a defocus or an isotropic shake lowers it."""
    vals = []
    for g in ('G1', 'G2'):
        a, r = m[g][tiles], ref[g][tiles]
        vals.append((a[:, 3 * k] + a[:, 3 * k + 1]).sum() / (r[:, 3 * k] + r[:, 3 * k + 1]).sum())
    return float(np.mean(vals))


def direction(m, ref, tiles, k=0):
    th = np.deg2rad(np.arange(0, 180, 15))
    R = []
    for t in th:
        c, s = np.cos(t), np.sin(t)
        num = den = 0.0
        for g in ('G1', 'G2'):
            a, r = m[g][tiles], ref[g][tiles]
            num += (c * c * a[:, 3 * k] + s * s * a[:, 3 * k + 1] + 2 * c * s * a[:, 3 * k + 2]).sum()
            den += (c * c * r[:, 3 * k] + s * s * r[:, 3 * k + 1] + 2 * c * s * r[:, 3 * k + 2]).sum()
        R.append(num / den)
    R = np.array(R)
    A = np.stack([np.ones_like(th), np.cos(2 * th), np.sin(2 * th)], 1)
    a, b, c = np.linalg.lstsq(A, R, rcond=None)[0]
    th_max = 0.5 * np.degrees(np.arctan2(c, b))      # direction of the most kept detail
    return float((th_max + 90) % 180), float(np.hypot(b, c) / a)


def summ(v, line=0.970):
    v = np.asarray(v, float)
    return 'n %3d median %.4f p10 %.4f min %.4f share<%.3f %.3f' % (
        len(v), np.median(v), np.percentile(v, 10), v.min(), line, (v < line).mean())
