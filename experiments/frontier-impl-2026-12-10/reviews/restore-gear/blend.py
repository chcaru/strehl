"""Review of lane restore-gear: the blend transfer, and a check that would notice a wrong stored cutoff (offline).

  python blend.py <probe dir> > blend.txt

1. Ports strehl-core `blend_transfer` (optical-restore.rs:566). Control: the port on all usable tiles must give the
   lane's `own` rows (results/round2/own.jsonl, green blend at 0.2).
2. Per stack: the engine's green blend at 0.2 on all tiles, on tiles shallower than 120 focus units only (power
   pooled, as the engine), tile-weighted (each tile's spectra divided by its own reference power in 0.10-0.20 before
   pooling), and the per-tile ratio medians of shallow and deep tiles of the SAME stack (the within-stack test of
   the lane's depth reading).
3. A check against a stored green cutoff fc_s that needs no fit of the stack's own: the reference spectrum's
   signal-to-noise in the bins between fc_s and 0.47 cycles/px. Diffraction leaves nothing above the true cutoff,
   so signal there (signal > 2 x noise in bins whose summed weight is large) says fc_s is too low. Also the
   model-free cube-root cutoff (`cube_root_cutoff`, :533) and green's own fit, each against fc_s.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tiles import C, STEP, fit_cutoff, load  # noqa: E402

PR = pathlib.Path(sys.argv[1])
LANE = pathlib.Path(__file__).resolve().parents[2] / 'restore-gear' / 'results' / 'round2'

T = 256
f1 = np.fft.fftfreq(T)
R = np.hypot(f1[:, None], f1[None, :])
B = np.minimum((R / 0.01).astype(int), 72)
COUNT = np.array([(B == b).sum() for b in range(72)], float)


def polyfit_w(x, y, w, deg):
    A = np.vander(x, deg + 1, increasing=True) * w[:, None]
    k, *_ = np.linalg.lstsq(A, y * w, rcond=None)
    return k


def blend_transfer(so, sr, nr):
    ok = (so > 0) & (sr > 0) & (sr >= 2.0 * np.maximum(nr, 0)) & (C > 0.02) & (C < 0.47)
    idx = np.where(ok)[0]
    if len(idx) < 8:
        return np.ones(72)
    hi = C[idx[-1]]
    k = polyfit_w(C[idx], np.sqrt(so[idx] / sr[idx]), np.sqrt(COUNT[idx]), 3)
    out, run = [], np.inf
    for c in C:
        v = np.polyval(k[::-1], min(max(c, 0.02), hi))
        run = min(run, v)
        out.append(min(max(run, 0.3), 1.15))
    return np.array(out)


def pooled(tiles, weights=None):
    w = np.ones(len(tiles)) if weights is None else weights
    so = sum(wi * np.array(t['own'][1]['signal']) for wi, t in zip(w, tiles)) / w.sum()
    sr = sum(wi * np.array(t['reference'][1]['signal']) for wi, t in zip(w, tiles)) / w.sum()
    nr = sum(wi * np.array(t['reference'][1]['noise']) for wi, t in zip(w, tiles)) / w.sum()
    return so, sr, nr


def depth_units(t, step):
    f = t['focus_p10_p50_p90']
    return (f[2] - f[0]) * step


def tile_ratio(t):
    so = np.array(t['own'][1]['signal'])[10:20]
    sr = np.array(t['reference'][1]['signal'])[10:20]
    ok = (so > 0) & (sr > 0)
    return float(np.sqrt(so[ok].mean() / sr[ok].mean())) if ok.any() else np.nan


def cube_root_cutoff(sig, fc):
    m = (C > 0.75 * fc) & (C < min(0.97 * fc, 0.49)) & (sig > 0)
    if m.sum() < 4:
        return None
    k = np.polyfit(C[m], np.cbrt(sig[m]), 1)
    return -k[1] / k[0] if k[0] < 0 else None


def above(sr, nr, fc):
    """Bins from fc to 0.47: count-weighted share of bins with signal > 2 x noise, and the pooled S/N there."""
    m = (C >= fc) & (C < 0.47)
    snr = sr[m] / np.maximum(nr[m], 1e-30)
    share = float((COUNT[m] * (snr > 2)).sum() / COUNT[m].sum())
    pooled_snr = float((COUNT[m] * sr[m]).sum() / max((COUNT[m] * nr[m]).sum(), 1e-30))
    return share, pooled_snr


def main():
    own_rows = {}
    for line in (LANE / 'own.jsonl').read_text().splitlines():
        r = json.loads(line)
        if r.get('tag') == 'own':
            own_rows[r['probe']] = r
    print('== 1. control: ported blend_transfer (green, at 0.2) against the lane\'s own rows')
    worst = 0
    for name in sorted(own_rows):
        v = load(name)
        if v is None or not v['tiles']:
            continue
        b = blend_transfer(*pooled(v['tiles']))[20]
        worst = max(worst, abs(b - own_rows[name]['blend_g'][0]))
    print('largest difference over %d probes: %.2e' % (len(own_rows), worst))

    print('\n== 2. green blend at 0.2: all tiles (engine), shallow (< 120 units) pooled, tile-weighted, and per tile')
    print('%-7s %4s %6s | %6s %6s %6s %6s | %s' % ('stack', 'n', 'shal', 'all', 'shal', 'tilew', 'tw-sh',
                                                  'per-tile ratio 0.1-0.2 median: shallow / deep (n)'))
    for name in ('prod-A', 'b1-A', 'b5-A', 'b6-A', 'b5-C', 'b6-C', 'g-A', 'b7-C', 'held-A', 'furn-A', 'dn1-A',
                 'dn2-A', 'dn3-A', 'dn4-A', 'bf-A', 'ld-A', 'sc-A', 'sc-C'):
        v = load(name)
        if v is None:
            continue
        st = STEP[name.split('-')[0]]
        t = v['tiles']
        d = np.array([depth_units(x, st) for x in t])
        sh = [x for x, dd in zip(t, d) if dd < 120]
        refp = np.array([np.array(x['reference'][1]['signal'])[10:20].clip(0).sum() for x in t])
        w = 1 / np.maximum(refp, 1e-30)
        b_all = blend_transfer(*pooled(t))[20]
        b_sh = blend_transfer(*pooled(sh))[20] if sh else np.nan
        b_tw = blend_transfer(*pooled(t, w))[20]
        wsh = np.array([wi for wi, dd in zip(w, d) if dd < 120])
        b_tws = blend_transfer(*pooled(sh, wsh))[20] if sh else np.nan
        r = np.array([tile_ratio(x) for x in t])
        rs, rd = r[d < 120], r[d >= 120]
        print('%-7s %4d %6d | %6.3f %6.3f %6.3f %6.3f | %s / %s (%d / %d)' % (
            name, len(t), len(sh), b_all, b_sh, b_tw, b_tws,
            '%.3f' % np.nanmedian(rs) if len(rs) else '-', '%.3f' % np.nanmedian(rd) if len(rd) else '-',
            len(rs), len(rd)))

    print('\n== 3. a check against a stored green cutoff fc_s (no fit of the stack\'s own needed)')
    print('   per stack and fc_s: share of bins in [fc_s, 0.47) with reference S/N > 2; pooled S/N there; '
          'green own fit; cube-root cutoff')
    cases = [('b5-C', [0.469, 0.437, 0.399, 0.371, 0.540]), ('b6-C', [0.477, 0.437, 0.405, 0.371]),
             ('b7-C', [0.477, 0.437, 0.405, 0.371]), ('b2-C', [0.477, 0.437, 0.405, 0.371]),
             ('b5-A', [0.572, 0.469, 0.437, 0.399]), ('prod-A', [0.464, 0.437, 0.394, 0.371]),
             ('g-A', [0.452, 0.437, 0.384, 0.371]), ('held-A', [0.436, 0.404, 0.371, 0.343]),
             ('dn2-A', [0.440, 0.404, 0.343]), ('bf-A', [0.600, 0.510])]
    for name, fcs in cases:
        v = load(name)
        if v is None or not v['tiles']:
            continue
        so, sr, nr = pooled(v['tiles'])
        g = fit_cutoff(sr)[0]
        print('%-7s n %3d green own %.3f' % (name, len(v['tiles']), g))
        for fc in fcs:
            share, ps = above(sr, nr, fc)
            cr = cube_root_cutoff(sr, fc)
            print('    fc_s %.3f: S/N>2 share above %.2f, pooled S/N above %.2f; cube-root %s; own/stored %.3f' % (
                fc, share, ps, '%.3f' % cr if cr else '-', g / fc))
        snr = sr / np.maximum(nr, 1e-30)
        print('    reference S/N per bin 0.33-0.48: %s' % ' '.join('%.1f' % x for x in snr[33:48]))


if __name__ == '__main__':
    main()
