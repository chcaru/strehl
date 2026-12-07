"""Does a short through-focus sweep reproduce the butterfly's whole-stack aperture verdict?

  python analyse.py <f56.npz> <f8.npz> <out.json>

Inputs are powers.py's per-tile, per-ring cross powers of the two butterfly stacks (f/5.6, 0.5 s,
2026-12-06; f/8, 1.0 s, marks 10 units lower, 2026-12-07), member 1 and member 3 of each base plane.
Plane k of the f/8 stack was commanded 10 units below plane k of the f/5.6 stack (the night's
stack8.py: the survey's best-focus shift), so the planes are compared by index.

Per tile and arm, the cross power of the reference band (0.06-0.15 cycles/px, the survey's) against
focus is fitted with A exp(-(z - z0)^2 / (2 s^2)) on a grid (aperture-sharpness-stack.py's `fit`,
unchanged: z0 in 1-unit steps, s from 10 to 80 units, A linear); then each ring's height at the
arm's own z0 with its own width. The ratio per ring is the square root of the ratio of the sums over
tiles (amplitude), with a bootstrap error over tiles (400 draws).

Tiles: lit (level above the 40th percentile of the f/5.6 stack's brightest plane per tile) and a good
fit in BOTH arms over the frames used (R^2 over R2_MIN, peak at least one spacing inside the frames,
width off the grid's ends, at least five frames and two on each side of the peak). A tile-frame
with a green sample at the clip is left out of that tile's fit (20 to 27 % of tile-frames on this
subject: its bright scales clip at the base exposure); no pixel mask (survey 2 section 3.5).
Selection never looks at the ratio.

Controls, each run through the same code: member 3 against member 1 of the same planes (the same
moment, one photosite apart: must read 1.00 in every ring, and 0 units of focus); a planted loss
(the f/8 arm's ring powers multiplied by a Gaussian blur's transfer, sigma 0.6 lattice samples: the
ratios must fall by the transfer's amplitude, the verdict must flip to f/5.6).

Windows: N planes (every plane, 8 units apart, or every second, 16 apart) centred on the busiest
plane (most tiles with their f/5.6 peak within 4 units of it, the calibration's "busiest position")
and on two other planes, against the whole stack's ratio over the same rings.
"""
import json
import sys

import numpy as np

CLIP = 15000  # DN over black (the A7CR clips at 15871 over its 512 black)
R2_MIN = 0.6
S_GRID = np.arange(10.0, 80.1, 2.0)
EDGES = np.array([0.03, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50])  # cycles per lattice sample
CPX = [[round(a / 2, 3), round(b / 2, 3)] for a, b in zip(EDGES[:-1], EDGES[1:])]
REF = (2, 3)
FINE = (3, 4, 5)  # 0.10-0.25 cycles/px
MID = (1, 2)      # 0.03-0.10 cycles/px


def fit(c, zz, z0_fixed=None, w=None):
    """c (N,F) -> A, z0, s, r2 per row (aperture-sharpness-stack.py's fit, with a weight per sample:
    w (N,F) in {0,1} leaves a tile's clipped frames out)."""
    N = len(c)
    w = np.ones_like(c) if w is None else w.astype(float)
    c = c * w
    nw = np.maximum(w.sum(1, keepdims=True), 1)
    tot = (w * (c - c.sum(1, keepdims=True) / nw) ** 2).sum(1)
    best = np.full(N, np.inf)
    A, Z, S = np.zeros(N), np.zeros(N), np.zeros(N)
    cc = (c ** 2).sum(1)
    if z0_fixed is None:
        z0s = np.arange(zz.min() - 30, zz.max() + 30.1, 1.0)
        for s in S_GRID:
            G = np.exp(-(zz[None, :] - z0s[:, None]) ** 2 / (2 * s * s))
            gg = np.maximum(w @ (G ** 2).T, 1e-30)            # N, K
            a = c @ G.T / gg
            res = cc[:, None] - a ** 2 * gg
            res = np.where(a > 0, res, np.inf)
            k = np.argmin(res, 1)
            r = res[np.arange(N), k]
            better = r < best
            best[better], A[better], Z[better], S[better] = r[better], a[np.arange(N), k][better], z0s[k][better], s
    else:
        Z = z0_fixed.copy()
        for s in S_GRID:
            G = np.exp(-(zz[None, :] - z0_fixed[:, None]) ** 2 / (2 * s * s)) * w
            gg = np.maximum((G ** 2).sum(1), 1e-30)
            a = (c * G).sum(1) / gg
            r = np.where(a > 0, cc - a ** 2 * gg, np.inf)
            better = r < best
            best[better], A[better], S[better] = r[better], a[better], s
    return A, Z, S, 1 - best / np.maximum(tot, 1e-30)


def arm_fit(cross, z, idx, clip):
    """cross (F, ny*nx, nb) over frames idx, clip (F, ny*nx) the tile-frames with a clipped green sample
    (left out of the fit) -> dict of the reference fit and ring heights."""
    zz = z[idx]
    w = ~clip[idx].T
    ref = cross[idx][:, :, list(REF)].sum(2).T
    A, Z, S, r2 = fit(ref, zz, w=w)
    rings = np.stack([fit(cross[idx][:, :, r].T, zz, z0_fixed=Z, w=w)[0] for r in range(cross.shape[2])], 1)
    step = np.median(np.diff(zz))
    inside = (Z >= zz.min() + step) & (Z <= zz.max() - step)
    # at least five unclipped frames, and one on each side of the peak
    lo = (w & (zz[None, :] < Z[:, None])).sum(1)
    hi = (w & (zz[None, :] > Z[:, None])).sum(1)
    good = (r2 > R2_MIN) & inside & (S > S_GRID[0]) & (S < S_GRID[-1]) & (A > 0) & (w.sum(1) >= 5) & (lo >= 2) & (hi >= 2)
    return {'A': A, 'z0': Z, 's': S, 'r2': r2, 'rings': rings, 'good': good}


def ratio(a, b, use, rng, boots=400):
    idx = np.nonzero(use)[0]
    if len(idx) < 8:
        return None
    ra, rb = a['rings'][idx], b['rings'][idx]
    amp = np.sqrt(ra.sum(0) / rb.sum(0))
    fine = np.sqrt(ra[:, list(FINE)].sum() / rb[:, list(FINE)].sum())
    mid = np.sqrt(ra[:, list(MID)].sum() / rb[:, list(MID)].sum())
    bs, bf, bm = [], [], []
    for _ in range(boots):
        p = rng.integers(0, len(idx), len(idx))
        bs.append(np.sqrt(ra[p].sum(0) / rb[p].sum(0)))
        bf.append(np.sqrt(ra[p][:, list(FINE)].sum() / rb[p][:, list(FINE)].sum()))
        bm.append(np.sqrt(ra[p][:, list(MID)].sum() / rb[p][:, list(MID)].sum()))
    dz = a['z0'][idx] - b['z0'][idx]
    return {'tiles': int(len(idx)),
            'amplitude_by_ring': [round(float(v), 3) for v in amp],
            'error_by_ring': [round(float(v), 3) for v in np.std(bs, 0)],
            'fine_0.10_0.25': round(float(fine), 3), 'fine_error': round(float(np.std(bf)), 3),
            'mid_0.03_0.10': round(float(mid), 3), 'mid_error': round(float(np.std(bm)), 3),
            'focus_shift_units_median': round(float(np.median(dz)), 2),
            'focus_shift_error': round(float(1.2533 * 1.4826 * np.median(np.abs(dz - np.median(dz))) / np.sqrt(len(dz))), 2),
            'width_ratio_median': round(float(np.median(a['s'][idx] / b['s'][idx])), 3)}


def main():
    a = np.load(sys.argv[1])
    b = np.load(sys.argv[2])
    out = sys.argv[3]
    F = min(len(a['focus']), len(b['focus']))
    ny = min(a['cross'].shape[2], b['cross'].shape[2])
    nx = min(a['cross'].shape[3], b['cross'].shape[3])

    def take(z, key, m):
        v = z[key][:F, m, :ny, :nx]
        return v.reshape((F, ny * nx) + v.shape[3:])
    za, zb = a['focus'][:F], b['focus'][:F]
    # Each arm on its own plane coordinate (units from its first plane): plane k of the f/8 stack was
    # commanded 10 units below plane k of the f/5.6 stack; one 4-unit step each (the last plane).
    z_a, z_b = za - za[0], zb - zb[0]
    xa1, xa3 = take(a, 'cross', 0), take(a, 'cross', 1)
    xb1, xb3 = take(b, 'cross', 0), take(b, 'cross', 1)
    ca1, ca3 = take(a, 'tmax', 0) >= CLIP, take(a, 'tmax', 1) >= CLIP
    cb1, cb3 = take(b, 'tmax', 0) >= CLIP, take(b, 'tmax', 1) >= CLIP
    la = take(a, 'level', 0)
    lit = la.max(0)
    body = lit > np.percentile(lit, 40)
    rng = np.random.default_rng(5)
    res = {'rings_cycles_per_px': CPX, 'fine_rings_cycles_per_px': [0.10, 0.25], 'planes': int(F),
           'tiles': int(ny * nx), 'lit_tiles': int(body.sum()),
           'clipped_tile_frames_share': [round(float(ca1.mean()), 3), round(float(cb1.mean()), 3)],
           'focus_a': [float(za[0]), float(za[-1])], 'focus_b': [float(zb[0]), float(zb[-1])]}

    allidx = np.arange(F)
    fa1, fa3 = arm_fit(xa1, z_a, allidx, ca1), arm_fit(xa3, z_a, allidx, ca3)
    fb1, fb3 = arm_fit(xb1, z_b, allidx, cb1), arm_fit(xb3, z_b, allidx, cb3)
    use = body & fa1['good'] & fb1['good']
    res['whole_stack'] = {
        'f8_over_f56': ratio(fb1, fa1, use, rng),
        'control_f56_member3_over_member1': ratio(fa3, fa1, body & fa1['good'] & fa3['good'], rng),
        'control_f8_member3_over_member1': ratio(fb3, fb1, body & fb1['good'] & fb3['good'], rng),
        'f8_over_f56_by_depth': {}}
    # Planted loss: Gaussian blur of sigma 0.6 lattice samples on the f/8 arm's ring heights.
    centres = 0.5 * (EDGES[:-1] + EDGES[1:])
    H2 = np.exp(-4 * np.pi ** 2 * 0.6 ** 2 * centres ** 2)
    planted = dict(fb1, rings=fb1['rings'] * H2[None, :])
    res['whole_stack']['planted_blur_sigma_0.6'] = {'expected_factor_by_ring': [round(float(np.sqrt(h)), 3) for h in H2],
                                                    'read': ratio(planted, fa1, use, rng)}
    # Is the gain uniform through the depth? Tiles by their f/5.6 best focus, five groups.
    q = np.nonzero(use)[0]
    edges = np.percentile(fa1['z0'][q], [0, 20, 40, 60, 80, 100])
    for i in range(5):
        sel = use & (fa1['z0'] >= edges[i]) & (fa1['z0'] <= edges[i + 1])
        r = ratio(fb1, fa1, sel, rng)
        res['whole_stack']['f8_over_f56_by_depth']['planes %.0f-%.0f' % (edges[i] / 8, edges[i + 1] / 8)] = r
    # The busiest plane: most tiles with the f/5.6 peak within 4 units.
    counts = [int((body & fa1['good'] & (np.abs(fa1['z0'] - zk) <= 4)).sum()) for zk in z_a]
    busiest = int(np.argmax(counts))
    res['busiest_plane'] = {'index': busiest, 'focus_f56': float(za[busiest]), 'tiles_within_4_units': counts[busiest]}
    windows = {}
    for centre_name, c in (('busiest', busiest), ('quarter', F // 4), ('three_quarters', 3 * F // 4)):
        for every in (1, 2):
            for n in (5, 7, 9, 13, 17, 25):
                half = (n // 2) * every
                if c - half < 0 or c + half >= F:
                    continue
                idx = np.arange(c - half, c + half + 1, every)
                ga, gb = arm_fit(xa1, z_a, idx, ca1), arm_fit(xb1, z_b, idx, cb1)
                g3 = arm_fit(xa3, z_a, idx, ca3)
                key = '%s %d planes %d apart' % (centre_name, n, 8 * every)
                windows[key] = {'centre_plane': c, 'frames_per_arm': int(n), 'span_units': int(2 * half * 8),
                                'f8_over_f56': ratio(gb, ga, body & ga['good'] & gb['good'], rng, boots=200),
                                'control_member3_over_member1': ratio(g3, ga, body & ga['good'] & g3['good'], rng, boots=200),
                                'planted_blur': ratio(dict(gb, rings=gb['rings'] * H2[None, :]), ga,
                                                      body & ga['good'] & gb['good'], rng, boots=200)}
                w = windows[key]['f8_over_f56']
                print(key, None if w is None else (w['tiles'], w['fine_0.10_0.25'], w['fine_error'], w['mid_0.03_0.10'],
                                                   w['focus_shift_units_median']), flush=True)
    res['windows'] = windows
    json.dump(res, open(out, 'w'), indent=1)
    ws = res['whole_stack']
    print(json.dumps({k: ws[k] for k in ('f8_over_f56', 'control_f56_member3_over_member1', 'control_f8_member3_over_member1')}, indent=1))
    print(json.dumps(ws['planted_blur_sigma_0.6'], indent=1))
    print(json.dumps({k: (v and (v['tiles'], v['fine_0.10_0.25'], v['mid_0.03_0.10'])) for k, v in ws['f8_over_f56_by_depth'].items()}, indent=1))


if __name__ == '__main__':
    main()
