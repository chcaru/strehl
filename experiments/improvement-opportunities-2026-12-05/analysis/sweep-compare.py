"""Compare glint through-focus fits between focus sweeps (time apart, or at other apertures).

  python sweep-compare.py <sweeps folder> <out.json> <label:f-number> ...   (first label is the reference)

Each sweep folder holds glints.npz and glints-rg.npz (sweep-glints.py). Per track a parabola in
focus position is fitted to the size on red and green photosites (as glint-fit.py): the smallest
size s0, its absolute focus position z0 and the growth a. Tracks are matched between sweeps by
position (within 4 px after removing the median displacement).

The wide parabola reads the minimum low (a disc's adaptive size grows nearly linearly far from
focus), so the smallest sample (median of the three smallest) and a near-focus parabola (samples
within 24 units of the smallest) are reported beside it and are the ones to quote.

Reported per sweep: s0 and disc growth for compact tracks, with the diffraction figure for a
point at that aperture (Gaussian-equivalent variance (0.42 lambda N)^2 plus 1/12 px^2 for the
photosite, N = 13.1 at the lens's f/5.6 as measured in November, scaled by the f-number,
lambda 0.56 um, pitch 3.76 um). Reported per pair against the reference: the paired change of
s0, of z0 (focus drift, or focus shift with aperture) and of growth (should scale as 1/N).
"""
import json
import pathlib
import sys

import numpy as np
from scipy.spatial import cKDTree

root = pathlib.Path(sys.argv[1])
out = sys.argv[2]
arms = [(a.split(':')[0], float(a.split(':')[1])) for a in sys.argv[3:]]
N_WIDE, PITCH, LAM = 13.1, 3.76, 0.56


def med(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 8:
        return {'n': int(len(v))}
    m = float(np.median(v))
    return {'n': int(len(v)), 'median': round(m, 3),
            'se': round(float(1.2533 * 1.4826 * np.median(np.abs(v - m)) / np.sqrt(len(v))), 3),
            'q25': round(float(np.percentile(v, 25)), 3), 'q75': round(float(np.percentile(v, 75)), 3)}


def fits(label):
    d = np.load(root / label / 'glints.npz')
    d2 = np.load(root / label / 'glints-rg.npz')
    focus = d['focus'].astype(float)
    offs = d['offsets']
    frame = d['frame']
    C, ok = d2['C'].astype(float), d2['ok'] & np.isfinite(d2['red'])[:, None]
    n, O = ok.shape
    fi = frame[:, None] + offs[None, :]
    inside = (fi >= 0) & (fi < len(focus))
    z = np.where(inside, focus[np.clip(fi, 0, len(focus) - 1)], np.nan)          # absolute focus per sample
    zc = z - focus[frame][:, None]
    size = 0.5 * (C[:, :, 0] + C[:, :, 1])
    m = ok & inside & np.isfinite(size) & (size < 30) & (size > 0)
    w = m.astype(float)
    zz = np.where(m, zc, 0)
    Z = np.stack([np.ones_like(zz), zz, zz * zz], 2)
    A = np.einsum('no,noi,noj->nij', w, Z, Z)
    b = np.einsum('no,noi->ni', w * np.where(m, size, 0), Z)
    good = m.sum(1) >= 7
    A[~good] = np.eye(3)
    sol = np.linalg.solve(A + 1e-9 * np.eye(3), b[..., None])[..., 0]
    with np.errstate(invalid='ignore', divide='ignore'):
        z0 = -sol[:, 1] / (2 * sol[:, 2])
        s0 = sol[:, 0] - sol[:, 1] ** 2 / (4 * sol[:, 2])
    lo = np.where(m, zc, np.inf).min(1)
    hi = np.where(m, zc, -np.inf).max(1)
    res = np.where(m, size - (sol[:, 0, None] + sol[:, 1, None] * zc + sol[:, 2, None] * zc ** 2), np.nan)
    with np.errstate(invalid='ignore'):
        rms = np.sqrt(np.nanmean(res ** 2, 1))
    good &= (sol[:, 2] > 1e-6) & (z0 > lo + 3) & (z0 < hi - 3) & np.isfinite(s0) & (rms < 2.0)
    peak = np.nanmax(np.where(m, d2['peak'], np.nan), 1)
    # near focus, without the wide parabola (a disc's size grows nearly linearly far out, so the wide
    # fit reads the minimum low): the smallest sample, and a parabola through the samples within
    # 24 units of it
    sz = np.where(m, size, np.inf)
    k = np.argmin(sz, 1)
    smin = np.sort(sz, 1)[:, :3]
    smin = np.where(np.isfinite(smin).all(1), np.median(smin, 1), np.nan)
    zk = np.take_along_axis(zc, k[:, None], 1)
    near = m & (np.abs(zc - zk) <= 24.5)
    wn = near.astype(float)
    zn = np.where(near, zc - zk, 0)
    Zn = np.stack([np.ones_like(zn), zn, zn * zn], 2)
    An = np.einsum('no,noi,noj->nij', wn, Zn, Zn)
    bn = np.einsum('no,noi->ni', wn * np.where(near, size, 0), Zn)
    gn = near.sum(1) >= 5
    An[~gn] = np.eye(3)
    sn = np.linalg.solve(An + 1e-9 * np.eye(3), bn[..., None])[..., 0]
    with np.errstate(invalid='ignore', divide='ignore'):
        z0n = -sn[:, 1] / (2 * sn[:, 2])
    gn &= (sn[:, 2] > 1e-6) & (np.abs(z0n) < 18)
    return {'pos': d['seed'].astype(float), 's0': s0, 'z0': z0 + focus[frame], 'a': sol[:, 2], 'good': good, 'peak': peak,
            'smin': smin, 'z0near': z0n + zk[:, 0] + focus[frame], 'goodnear': gn}


res = {'arms': {}, 'pairs': {}}
data = {}
for label, fnum in arms:
    f = fits(label)
    data[label] = f
    n_eff = N_WIDE * fnum / 5.6
    diff = (0.42 * LAM * n_eff / PITCH) ** 2 + 1 / 12
    g = f['good']
    compact = g & (f['s0'] > 0.2) & (f['s0'] < diff + 3.0)
    res['arms'][label] = {'f_number': fnum, 'tracks': int(len(g)), 'fitted': int(g.sum()), 'compact': int(compact.sum()),
                          'diffraction_px2': round(diff, 3), 's0_px2_compact': med(f['s0'][compact]),
                          'smallest_sample_px2_compact': med(f['smin'][compact]),
                          'smallest_sample_px2_lowest_decile': round(float(np.nanpercentile(f['smin'][compact], 10)), 3) if compact.sum() > 20 else None,
                          's0_px2_lowest_decile': round(float(np.percentile(f['s0'][compact], 10)), 3) if compact.sum() > 20 else None,
                          'disc_px_per_unit_compact': med(3.17 * np.sqrt(f['a'][compact])),
                          'disc_px_per_unit_all_fitted_q90': round(float(np.percentile(3.17 * np.sqrt(f['a'][g]), 90)), 3) if g.sum() > 20 else None}
ref_label, ref_f = arms[0]
R = data[ref_label]
for label, fnum in arms[1:]:
    B = data[label]
    ga, gb = np.nonzero(R['good'])[0], np.nonzero(B['good'])[0]
    tree = cKDTree(B['pos'][gb])
    dist, idx = tree.query(R['pos'][ga], distance_upper_bound=12)
    hit = np.isfinite(dist)
    shift = np.median(B['pos'][gb][idx[hit]] - R['pos'][ga][hit], 0)
    dist, idx = tree.query(R['pos'][ga] + shift, distance_upper_bound=4)
    hit = np.isfinite(dist)
    a, b = ga[hit], gb[idx[hit]]
    both = (R['s0'][a] < 8) & (B['s0'][b] < 12) & (R['s0'][a] > 0.2)
    a, b = a[both], b[both]
    res['pairs'][label + ' minus ' + ref_label] = {
        'matched': int(len(a)), 'median_displacement_px': [round(float(v), 2) for v in shift],
        's0_change_px2': med(B['s0'][b] - R['s0'][a]),
        'smallest_sample_change_px2': med(B['smin'][b] - R['smin'][a]),
        'z0_near_focus_change_units': med((B['z0near'][b] - R['z0near'][a])[R['goodnear'][a] & B['goodnear'][b]]),
        'diffraction_change_px2': round(float((0.42 * LAM * N_WIDE / 5.6 / PITCH) ** 2 * (fnum ** 2 - ref_f ** 2)), 3),
        'z0_change_units': med(B['z0'][b] - R['z0'][a]),
        'growth_ratio_disc': med(np.sqrt(B['a'][b] / R['a'][a])), 'growth_ratio_expected': round(ref_f / fnum, 3)}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
