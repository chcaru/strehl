"""Robustness of the butterfly's single-frame verdict to the choices analyse.py makes.

  python variants.py <f56.npz> <f8.npz> <out.json>

Same fits as analyse.py (imported), over the whole stack, with:
  A  as analyse.py (clipped tile-frames left out of each tile's fit);
  B  only tiles that never clip in any plane of either arm (nothing left out);
  C  B, per-tile median of the amplitude ratios instead of the ratio of sums;
  D  B, R^2 over 0.8 in both arms;
  E  B, member 3 of f/8 against member 3 of f/5.6 (another sampling phase, the same frames' moment);
  F  B, by the tile's level (lower and upper half of the selected tiles' f/5.6 level).
"""
import json
import sys

import numpy as np

import analyse as an


def main():
    a, b = np.load(sys.argv[1]), np.load(sys.argv[2])
    F = min(len(a['focus']), len(b['focus']))
    ny = min(a['cross'].shape[2], b['cross'].shape[2])
    nx = min(a['cross'].shape[3], b['cross'].shape[3])

    def take(z, key, m):
        v = z[key][:F, m, :ny, :nx]
        return v.reshape((F, ny * nx) + v.shape[3:])
    za, zb = a['focus'][:F] - a['focus'][0], b['focus'][:F] - b['focus'][0]
    idx = np.arange(F)
    clip = {k: take(z, 'tmax', m) >= an.CLIP for k, z, m in (('a1', a, 0), ('a3', a, 1), ('b1', b, 0), ('b3', b, 1))}
    never = ~(clip['a1'].any(0) | clip['b1'].any(0) | clip['a3'].any(0) | clip['b3'].any(0))
    lvl = take(a, 'level', 0).max(0)
    body = lvl > np.percentile(lvl, 40)
    fits = {'a1': an.arm_fit(take(a, 'cross', 0), za, idx, clip['a1']),
            'a3': an.arm_fit(take(a, 'cross', 1), za, idx, clip['a3']),
            'b1': an.arm_fit(take(b, 'cross', 0), zb, idx, clip['b1']),
            'b3': an.arm_fit(take(b, 'cross', 1), zb, idx, clip['b3'])}
    rng = np.random.default_rng(5)
    res = {'never_clipped_lit_tiles': int((body & never).sum())}
    A = body & fits['a1']['good'] & fits['b1']['good']
    res['A'] = an.ratio(fits['b1'], fits['a1'], A, rng)
    B = A & never
    res['B'] = an.ratio(fits['b1'], fits['a1'], B, rng)
    i = np.nonzero(B)[0]
    pt = np.sqrt(fits['b1']['rings'][i] / np.maximum(fits['a1']['rings'][i], 1e-30))
    res['C_median_of_tiles'] = [round(float(np.median(pt[:, r])), 3) for r in range(pt.shape[1])]
    D = B & (fits['a1']['r2'] > 0.8) & (fits['b1']['r2'] > 0.8)
    res['D'] = an.ratio(fits['b1'], fits['a1'], D, rng)
    E = body & never & fits['a3']['good'] & fits['b3']['good']
    res['E_member3'] = an.ratio(fits['b3'], fits['a3'], E, rng)
    med = np.median(lvl[i])
    res['F_dim_half'] = an.ratio(fits['b1'], fits['a1'], B & (lvl <= med), rng)
    res['F_bright_half'] = an.ratio(fits['b1'], fits['a1'], B & (lvl > med), rng)
    # level ratio f/8 over f/5.6 at each tile's own best focus (the exposure normalisation's size)
    lb, la = take(b, 'level', 0), take(a, 'level', 0)
    kb = np.clip(np.searchsorted(zb, fits['b1']['z0'][i]), 0, F - 1)
    ka = np.clip(np.searchsorted(za, fits['a1']['z0'][i]), 0, F - 1)
    res['level_ratio_at_best_focus_median'] = round(float(np.median(lb[kb, i] / la[ka, i])), 3)
    json.dump(res, open(sys.argv[3], 'w'), indent=1)
    for k, v in res.items():
        if isinstance(v, dict):
            print(k, v['tiles'], v['amplitude_by_ring'], 'fine', v['fine_0.10_0.25'], '+-', v['fine_error'],
                  'mid', v['mid_0.03_0.10'], 'dz', v['focus_shift_units_median'])
        else:
            print(k, v)


if __name__ == '__main__':
    main()


def scene_referred(argv):
    """G: one scene-referred threshold for both arms. The arm's gain g (median over lit tiles and
    planes of its level over the other arm's at the same plane index) puts the threshold at
    T / g_max * g_arm, so the same highlights are left out of both arms' fits whatever their
    exposures; T from CLIP down to a quarter of it."""
    a, b = np.load(argv[1]), np.load(argv[2])
    F = min(len(a['focus']), len(b['focus']))
    ny = min(a['cross'].shape[2], b['cross'].shape[2])
    nx = min(a['cross'].shape[3], b['cross'].shape[3])

    def take(z, key, m):
        v = z[key][:F, m, :ny, :nx]
        return v.reshape((F, ny * nx) + v.shape[3:])
    za, zb = a['focus'][:F] - a['focus'][0], b['focus'][:F] - b['focus'][0]
    idx = np.arange(F)
    la, lb = take(a, 'level', 0), take(b, 'level', 0)
    lvl = la.max(0)
    body = lvl > np.percentile(lvl, 40)
    g = float(np.median((lb / np.maximum(la, 1))[:, body]))
    ga, gb = 1.0 / max(g, 1.0), min(g, 1.0) / max(g, 1.0) * g
    ga, gb = (1.0, g) if g >= 1 else (1.0 / g, 1.0)
    gmax = max(ga, gb)
    rng = np.random.default_rng(5)
    out = {'gain_f8_over_f56': round(g, 3)}
    xa, xb = take(a, 'cross', 0), take(b, 'cross', 0)
    ta, tb = take(a, 'tmax', 0), take(b, 'tmax', 0)
    for frac in (1.0, 0.75, 0.5, 0.25):
        T = an.CLIP * frac
        ca = ta >= T / gmax * ga
        cb = tb >= T / gmax * gb
        fa, fb = an.arm_fit(xa, za, idx, ca), an.arm_fit(xb, zb, idx, cb)
        use = body & fa['good'] & fb['good']
        r = an.ratio(fb, fa, use, rng)
        out['T %.2f' % frac] = r
        print('T', frac, r['tiles'], r['amplitude_by_ring'], 'fine', r['fine_0.10_0.25'], '+-', r['fine_error'],
              'mid', r['mid_0.03_0.10'], 'dz', r['focus_shift_units_median'])
    json.dump(out, open(argv[3], 'w'), indent=1)


def windows(argv):
    """W: short sweeps (N planes centred on plane c, every plane or every second) with only the tiles
    that never clip in either arm within the window's frames, against the whole stack's B."""
    a, b = np.load(argv[1]), np.load(argv[2])
    F = min(len(a['focus']), len(b['focus']))
    ny = min(a['cross'].shape[2], b['cross'].shape[2])
    nx = min(a['cross'].shape[3], b['cross'].shape[3])

    def take(z, key, m):
        v = z[key][:F, m, :ny, :nx]
        return v.reshape((F, ny * nx) + v.shape[3:])
    za, zb = a['focus'][:F] - a['focus'][0], b['focus'][:F] - b['focus'][0]
    lvl = take(a, 'level', 0).max(0)
    body = lvl > np.percentile(lvl, 40)
    xa, xb, xa3 = take(a, 'cross', 0), take(b, 'cross', 0), take(a, 'cross', 1)
    ca, cb, ca3 = take(a, 'tmax', 0) >= an.CLIP, take(b, 'tmax', 0) >= an.CLIP, take(a, 'tmax', 1) >= an.CLIP
    rng = np.random.default_rng(5)
    out = {}
    for c in range(6, F - 6, 6):
        for n, every in ((25, 1), (13, 2), (13, 1), (9, 2), (7, 2)):
            half = (n // 2) * every
            if c - half < 0 or c + half >= F:
                continue
            idx = np.arange(c - half, c + half + 1, every)
            never = ~(ca[idx].any(0) | cb[idx].any(0))
            fa, fb = an.arm_fit(xa, za, idx, ca), an.arm_fit(xb, zb, idx, cb)
            f3 = an.arm_fit(xa3, za, idx, ca3)
            use = body & never & fa['good'] & fb['good']
            r = an.ratio(fb, fa, use, rng, boots=200)
            ctl = an.ratio(f3, fa, body & never & fa['good'] & f3['good'] & ~ca3[idx].any(0), rng, boots=200)
            # The calibration's free control: the f/8 arm's frames split into its even and odd frames.
            fe, fo = an.arm_fit(xb, zb, idx[0::2], cb), an.arm_fit(xb, zb, idx[1::2], cb)
            halves = an.ratio(fo, fe, body & never & fe['good'] & fo['good'], rng, boots=200)
            key = 'plane %d, %d frames %d apart' % (c, n, 8 * every)
            out[key] = {'never_clipped_lit': int((body & never).sum()), 'f8_over_f56': r, 'control_member3': ctl, 'control_halves': halves}
            if r is not None:
                print(key, (body & never).sum(), r['tiles'], 'fine', r['fine_0.10_0.25'], '+-', r['fine_error'], 'mid',
                      r['mid_0.03_0.10'], 'dz', r['focus_shift_units_median'], '+-', r['focus_shift_error'],
                      '| ctl fine', None if ctl is None else ctl['fine_0.10_0.25'],
                      '| halves', None if halves is None else (halves['tiles'], halves['fine_0.10_0.25'], halves['fine_error']), flush=True)
            else:
                print(key, (body & never).sum(), 'too few tiles', flush=True)
    json.dump(out, open(argv[3], 'w'), indent=1)
