"""Lane pair: the fold-free unit (planphotons.py of experiments/frontier-2026-12-10/rig, adapted to this lane's
reductions) and the depth-coverage reading from the focus positions.

  python photons.py <out.json>

Reductions: C:/strehl-scratch/impl/pair/m/<tag>/ (the audit's measure_stack.py, 256 px tiles on the sensor grid; one
member's two green lattices per group: lat_cross = signal power, lat_auto - lat_cross = noise of one lattice, per band
B1 0.06-0.15 / B2 0.15-0.30 / B3 0.30-0.50 cycles/px). Positions are each group's recorded member focus (groups.json).
Capture seconds from the run's events.jsonl (first focus_intent to last capture_buffered), as planphotons.

Unit (planphotons, "model noise"): I = sum over planes of S_p / N, N from the sensor model at the tile's level
(gain 0.400 DN/e-, read 3.3 e-), B over A pooled over tiles, per capture second. Controls on A: every second plane over
all (0.50), odd over even (1.00): both pass for any estimator that adds over planes, so they do not test the noise
term; the noise term is checked by the measured auto - cross on each tile's defocused planes against the model ratio
(the light). Null: B6 over B5, the same plan twice.

Depth: per tile and band, the through-focus peak z* of the fine arm (a Gaussian through the three planes around the
maximum, in log S), and the peak height of each arm the same way, over the tile's level squared. The coarse arm's
expected loss at a tile is the fine arm's own curve read at the distance d from z* to the coarse arm's nearest plane.
"""
import json
import pathlib
import sys

import numpy as np

M = pathlib.Path('C:/strehl-scratch/impl/pair/m')
RIG = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
FOLDER = {'B1': 'stack-1796946742382-8919', 'B2': 'stack-1796947486220-8919', 'B3': 'stack-1796950545381-8919',
          'B4': 'stack-1796951535639-8919', 'B5': 'stack-1796952361956-8919', 'B6': 'stack-1796952647213-8919',
          'B7': 'stack-1796952883206-8919'}
BANDS = ('B1', 'B2', 'B3')
GAIN, READ = 0.400, 3.3


def journal_seconds(folder):
    t0 = t1 = None
    for line in (folder / 'events.jsonl').open(encoding='utf-8'):
        if not line.strip():
            continue
        e = json.loads(line)
        if e['event'] == 'focus_intent' and t0 is None:
            t0 = e['unix_ms']
        if e['event'] == 'capture_buffered':
            t1 = e['unix_ms']
    return (t1 - t0) / 1000.0


def load(tag):
    G = json.loads((M / tag / 'groups.json').read_text())
    pos, S, A, L, C = [], [], [], [], []
    for gi, g in enumerate(G):
        f = M / tag / ('%04d.npz' % gi)
        if g['tier'] != 'base' or g['members'] != 4:
            continue
        assert f.exists(), f
        r = np.load(f)
        pos.append(float(np.mean(g['focus'])))
        S.append(r['lat_cross'])
        A.append(r['lat_auto'])
        L.append(r['lat_level'])
        C.append(r['clip_frac'])
    S, A = np.stack(S), np.stack(A)
    return dict(pos=np.array(pos), S=S, N=A - S, L=np.stack(L), C=np.stack(C), secs=journal_seconds(RIG / FOLDER[tag]))


def sub(x, idx):
    y = dict(x)
    for k in ('pos', 'S', 'N', 'L', 'C'):
        y[k] = x[k][idx]
    y['secs'] = x['secs'] * len(idx) / len(x['pos'])
    return y


def pooled(a, b, sel, boot=1000, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for k in range(3):
        va, vb = a[..., k][sel], b[..., k][sel]
        r = float(vb.sum() / va.sum())
        j = rng.integers(0, len(va), (boot, len(va)))
        bs = vb[j].sum(1) / va[j].sum(1)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        out.append((r, float(lo), float(hi)))
    return out


def model_n(L):
    e = np.maximum(np.nanmedian(L, 0), 1.0) / GAIN
    return (e + READ ** 2) / e ** 2


def selection(a, b):
    peak = np.nanargmax(a['S'][..., 0], 0)
    snr_peak = np.nanmax(a['S'][..., 0], 0) / np.nanmedian(a['N'][..., 0], 0)
    edge = max(1, round(0.04 * len(a['pos'])))
    return (a['C'].max(0) == 0) & (b['C'].max(0) == 0) & (snr_peak > 8) & (peak >= edge) & (peak < len(a['pos']) - edge)


def info_model(x):
    return np.nansum(x['S'], 0) / model_n(x['L'])[..., None]


def far_noise(x, sel, k):
    v = []
    for y, xx in zip(*np.nonzero(sel)):
        m = x['S'][:, y, xx, k] < 0.1 * np.nanmax(x['S'][:, y, xx, k])
        v.append(np.nanmedian(x['N'][:, y, xx, k][m]) if m.sum() >= 3 else np.nan)
    return np.array(v)


def compare(ta, tb, a, b, sel=None):
    if sel is None:
        sel = selection(a, b)
    Ia, Ib = info_model(a), info_model(b)
    r = pooled(Ia, Ib, sel)
    per_s = [(v[0] * a['secs'] / b['secs'], v[1] * a['secs'] / b['secs'], v[2] * a['secs'] / b['secs']) for v in r]
    lvl = float(np.nanmedian(np.nanmedian(b['L'], 0)[sel]) / np.nanmedian(np.nanmedian(a['L'], 0)[sel]))
    mod = float(np.nanmedian((model_n(b['L']) / model_n(a['L']))[sel]))
    far = [float(np.nanmedian(far_noise(b, sel, k) / far_noise(a, sel, k))) for k in range(3)]
    res = dict(a=ta, b=tb, planes=[len(a['pos']), len(b['pos'])], seconds=[a['secs'], b['secs']], tiles=int(sel.sum()),
               level_b_over_a=lvl, b_over_a=r, b_over_a_per_second=per_s,
               noise_model_b_over_a=mod, noise_defocused_measured_b_over_a=far)
    print('%s over %s: planes %d / %d, seconds %.1f / %.1f, tiles %d, level x%.3f' % (
        tb, ta, len(b['pos']), len(a['pos']), b['secs'], a['secs'], sel.sum(), lvl))
    print('   summed S/N (model noise) B over A   ' + '  '.join('%s %.3f [%.3f, %.3f]' % (n, *v) for n, v in zip(BANDS, r)))
    print('   per capture second                  ' + '  '.join('%s %.3f [%.3f, %.3f]' % (n, *v) for n, v in zip(BANDS, per_s)))
    print('   noise per plane: model %.3f; measured on defocused planes %s' % (mod, ' / '.join('%.3f' % v for v in far)))
    return res, sel


def gpeak(z, s):
    """Peak position and height of a through-focus curve: Gaussian through the three planes around the maximum."""
    i = int(np.nanargmax(s))
    if i == 0 or i == len(s) - 1 or np.any(s[i - 1:i + 2] <= 0):
        return np.nan, np.nan, np.nan
    y0, y1, y2 = np.log(s[i - 1:i + 2])
    h = (z[i + 1] - z[i - 1]) / 2.0
    den = y0 - 2 * y1 + y2
    if den >= 0:
        return np.nan, np.nan, np.nan
    dz = 0.5 * h * (y0 - y2) / den
    if abs(dz) > h:
        return np.nan, np.nan, np.nan
    peak = y1 - 0.25 * (y0 - y2) * dz / h
    sig2 = -h * h / den  # log S = peak - (z - z*)^2 / (2 sig2)
    return z[i] + dz, float(np.exp(peak)), float(np.sqrt(sig2))


def depth(fa, fb, sel):
    """fa: list of fine-arm loads (repeats), fb: list of coarse-arm loads. Per tile and band."""
    ny, nx = sel.shape
    rows = []
    zb = np.unique(np.round(np.concatenate([b['pos'] for b in fb])))
    for y, x in zip(*np.nonzero(sel)):
        for k in range(3):
            pa = [gpeak(a['pos'], a['S'][:, y, x, k]) for a in fa]
            pb = [gpeak(b['pos'], b['S'][:, y, x, k]) for b in fb]
            if any(np.isnan(p[0]) for p in pa + pb):
                continue
            z = np.mean([p[0] for p in pa])
            sig = np.mean([p[2] for p in pa])
            la = np.mean([np.nanmedian(a['L'][:, y, x]) for a in fa])
            lb = np.mean([np.nanmedian(b['L'][:, y, x]) for b in fb])
            ha = np.mean([p[1] for p in pa])  # S is contrast power already
            hb = np.mean([p[1] for p in pb])
            # the height each arm's planes reach: the curve read at the nearest plane, sampled heights
            sa_best = np.mean([np.nanmax(a['S'][:, y, x, k]) for a in fa])
            sb_best = np.mean([np.nanmax(b['S'][:, y, x, k]) for b in fb])
            d = float(np.min(np.abs(zb - z)))
            rows.append(dict(y=int(y), x=int(x), band=k, z=float(z), sigma=float(sig), d_coarse=d,
                             peak_ratio=float(hb / ha), best_plane_ratio=float(sb_best / sa_best),
                             predicted_best_plane=float(np.exp(-d * d / (2 * sig * sig))),
                             zb_peak=float(np.mean([p[0] for p in pb]))))
    return rows


def main(out):
    T = {t: load(t) for t in ('B5', 'B6', 'B7', 'B2', 'B1', 'B3', 'B4') if (M / t / 'groups.json').exists()}
    res = {}
    a = T['B5']
    sel = selection(a, a)
    n = len(a['pos'])
    even, odd = np.arange(0, n, 2), np.arange(1, n, 2)
    c_half = pooled(info_model(a), info_model(sub(a, even)), sel)
    c_oe = pooled(info_model(sub(a, even)), info_model(sub(a, odd)), sel)
    res['control_a_half_over_all_B5'] = c_half
    res['control_b_odd_over_even_B5'] = c_oe
    print('control (a) every second plane of B5 over all (0.50 +- 5 %):', ' '.join('%.3f [%.3f, %.3f]' % v for v in c_half))
    print('control (b) odd planes of B5 over even (1.00 +- 3 %):     ', ' '.join('%.3f [%.3f, %.3f]' % v for v in c_oe))
    # failing input for (b): odd planes against even planes with the even ones' level quartered (a light change the
    # unit must see as 0.25 x 4 = ... in model noise: S scales with level^2, N model with ~1/level -> reads ~0.25)
    od = sub(a, odd)
    q = dict(od)
    q['L'] = od['L'] / 4.0  # S is contrast power (normalised by level^2): unchanged by the light
    c_fail = pooled(info_model(sub(a, even)), info_model(q), sel)
    res['control_b_fails_on_quarter_light'] = c_fail
    print('control (b) failing input: odd planes at a quarter of the light (expect about 0.25):', ' '.join('%.3f' % v[0] for v in c_fail))
    pairs = [('B5', 'B6'), ('B6', 'B5'), ('B6', 'B7'), ('B5', 'B7'), ('B5', 'B2'), ('B6', 'B2'), ('B1', 'B2'), ('B1', 'B7'),
             ('B5', 'B3'), ('B5', 'B4'), ('B6', 'B4'), ('B7', 'B2'), ('B3', 'B4'), ('B5', 'B1')]
    sels = {}
    for ta, tb in pairs:
        if ta in T and tb in T:
            # tiles chosen on the fine arm B5 for every comparison (one tile set; never on the arm being judged)
            s = selection(T['B5'], T[tb]) & selection(T['B5'], T[ta])
            r, _ = compare(ta, tb, T[ta], T[tb], s)
            res['%s_over_%s' % (tb, ta)] = r
            sels[(ta, tb)] = s
    if all(t in T for t in ('B5', 'B6', 'B7', 'B2')):
        s = selection(T['B5'], T['B7']) & selection(T['B5'], T['B2']) & selection(T['B6'], T['B6'])
        rows = depth([T['B5'], T['B6']], [T['B7'], T['B2']], s)
        res['depth_step20_vs_step9'] = rows
        null_rows = depth([T['B5']], [T['B6']], s)
        res['depth_null_B6_vs_B5'] = null_rows
        for name, rr in (('B7+B2 (3.2 s, step 20) over B5+B6 (1 s, step 9)', rows), ('null: B6 over B5', null_rows)):
            print('depth:', name)
            for k in range(3):
                v = [x for x in rr if x['band'] == k]
                if not v:
                    continue
                d = np.array([x['d_coarse'] for x in v])
                pr = np.array([x['peak_ratio'] for x in v])
                br = np.array([x['best_plane_ratio'] for x in v])
                pb = np.array([x['predicted_best_plane'] for x in v])
                sg = np.array([x['sigma'] for x in v])
                print('  %s: tiles %d, through-focus sigma (power) median %.1f units; peak height ratio median %.3f' % (
                    BANDS[k], len(v), np.median(sg), np.median(pr)))
                for lo, hi in ((0, 2.5), (2.5, 5), (5, 7.5), (7.5, 10.01)):
                    m = (d >= lo) & (d < hi)
                    if m.sum():
                        print('     d to nearest coarse plane %4.1f-%4.1f: n %3d  best-plane ratio median %.3f  predicted %.3f' % (
                            lo, hi, m.sum(), np.median(br[m]), np.median(pb[m])))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
