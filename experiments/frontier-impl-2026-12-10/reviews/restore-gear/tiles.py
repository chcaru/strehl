"""Review of lane restore-gear: what the lane's probes say tile by tile (offline, numpy; no render).

  python tiles.py <probe dir> > tiles.txt

Ports strehl-core's `fit_cutoff` and `fit_cutoff_joint` (optical-restore.rs:389, :437) to numpy. Control first: the
port must give each probe's `own` row of the lane (results/round2/own.jsonl) for the joint and per-channel fits.
Then, for the f/8 stacks near 56 360 and 59 800:

  1. Per stack: tiles, their places (x0, y0), the share of the pooled green reference power each tile carries in the
     fit band 0.20-0.49 cycles/px, the effective number of tiles (sum p)^2 / sum p^2, per-channel own fits.
  2. B5, B6, B1: single-tile and leave-one-tile-out joint and green fits.
  3. The null of the lane (random 8 of the product stack's 33 tiles): effective tile count of the draws, and
     cutoff spread for draws whose effective count is as low as B5's.
  4. Which tiles the 1-tile (3.2 s) stacks used: the same place on the subject?
  5. The blend ratio per tile (0.10-0.20 cycles/px, green, sqrt(S_out / S_ref), as the lane's family.py) against
     depth extent in frames and in focus units (frames x step), per stack: is the 120 unit break a property of the
     stack or of the tile?
"""
import json
import pathlib
import sys

import numpy as np

PR = pathlib.Path(sys.argv[1])
LANE = pathlib.Path(__file__).resolve().parents[2] / 'restore-gear' / 'results' / 'round2'
C = (np.arange(72) + 0.5) * 0.01
WL = [0.600, 0.535, 0.465]
FIT = (C > 0.20) & (C < 0.49)
STEP = {'prod': 20, 'b1': 9, 'b5': 9, 'b6': 9, 'b3': 14, 'b4': 14, 'b2': 20, 'b7': 20, 'g': 20,
        'held': 20, 'furn': 20, 'dn1': 4, 'dn2': 4, 'dn3': 4, 'dn4': 4, 'bf': 8, 'ld': 6, 'sc': 7}


def mtf_d(s):
    s = np.clip(s, 0.0, 1.0)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


SINC = np.sinc(C)


def fit_cutoff(sig):
    cube = np.cbrt(np.maximum(sig[FIT], 0.0))
    best = (np.inf, 0, 0)
    for a in range(126):
        fc = 0.40 + 0.004 * a
        base = (mtf_d(C[FIT] / fc) * SINC[FIT]) ** 2
        for b in range(57):
            al = 0.4 + 0.05 * b
            m = np.cbrt(C[FIT] ** (-al) * base)
            k = (cube * m).sum() / max((m * m).sum(), 1e-30)
            r = np.sqrt(((cube - k * m) ** 2).sum() / FIT.sum())
            if r < best[0]:
                best = (r, fc, al)
    return best[1], best[2], best[0]


def fit_joint(sigs):
    cubes = [np.cbrt(np.maximum(s[FIT], 0.0)) for s in sigs]
    best = (np.inf, 0)
    for a in range(126):
        fg = 0.40 + 0.004 * a
        tot = 0.0
        for c, cube in enumerate(cubes):
            fc = fg * WL[1] / WL[c]
            base = (mtf_d(C[FIT] / fc) * SINC[FIT]) ** 2
            power = max((cube * cube).sum(), 1e-300)
            ch = np.inf
            for b in range(41):
                al = 0.1 * b
                m = np.cbrt(C[FIT] ** (-al) * base)
                k = (cube * m).sum() / max((m * m).sum(), 1e-30)
                ch = min(ch, ((cube - k * m) ** 2).sum() / power)
            tot += ch
        if tot < best[0]:
            best = (tot, fg)
    return best[1], best[0]


def load(name):
    p = PR / (name + '.json')
    if not p.exists():
        return None
    return json.loads(p.read_text())


def ref(tiles, c):
    return np.mean([np.array(t['reference'][c]['signal']) for t in tiles], axis=0)


def out(tiles, c):
    return np.mean([np.array(t['own'][c]['signal']) for t in tiles], axis=0)


def fits(tiles):
    j = fit_joint([ref(tiles, c) for c in range(3)])
    own = [fit_cutoff(ref(tiles, c))[0] for c in range(3)]
    return j, own


def shares(tiles):
    p = np.array([np.array(t['reference'][1]['signal'])[FIT].clip(0).sum() for t in tiles])
    return p / p.sum()


def neff(p):
    return p.sum() ** 2 / (p ** 2).sum()


def tile_ratio(t):
    so = np.array(t['own'][1]['signal'])
    sr = np.array(t['reference'][1]['signal'])
    b = slice(10, 20)
    ok = (so[b] > 0) & (sr[b] > 0)
    return float(np.sqrt(so[b][ok].mean() / sr[b][ok].mean())) if ok.any() else float('nan')


def main():
    own_rows = {}
    for line in (LANE / 'own.jsonl').read_text().splitlines():
        r = json.loads(line)
        if r.get('tag') == 'own':
            own_rows[r['probe']] = r
    print('== 0. control: numpy port against the lane\'s own rows (joint green; own R, G, B)')
    worst = 0.0
    for name in ('b5-A', 'b6-A', 'b1-A', 'prod-A', 'g-A', 'held-A', 'dn2-A', 'b7-A', 'bf-A'):
        v = load(name)
        if v is None or name not in own_rows:
            continue
        (jg, jr), own = fits(v['tiles'])
        r = own_rows[name]
        d = max(abs(jg - r['joint_g']), *(abs(a - b) for a, b in zip(own, r['own_fit'])))
        worst = max(worst, d)
        print('%-7s port joint %.3f (rms %.4f) own %s | lane joint %.3f (rms %.4f) own %s' % (
            name, jg, jr, ' '.join('%.3f' % x for x in own), r['joint_g'], r['joint_rms'],
            ' '.join('%.3f' % x for x in r['own_fit'])))
    print('largest difference %.4f' % worst)

    print('\n== 1. per stack: tiles, power shares in the fit band, effective tile count, own fits R G B')
    for name in ('prod-A', 'b1-A', 'b5-A', 'b6-A', 'b5-C', 'b6-C', 'g-A', 'b2-A', 'b3-A', 'b4-A', 'b7-A', 'b7-C',
                 'held-A', 'furn-A', 'dn1-A', 'dn2-A', 'dn3-A', 'dn4-A', 'bf-A'):
        v = load(name)
        if v is None:
            continue
        t = v['tiles']
        p = shares(t)
        (jg, jr), own = fits(t)
        order = np.argsort(-p)
        print('%-7s n %3d  n_eff %5.2f  top shares %s  joint %.3f  own R/G/B %.3f/%.3f/%.3f  R/G %.2f (diffraction 0.89)' % (
            name, len(t), neff(p), ' '.join('%.2f' % x for x in p[order][:4]), jg, own[0], own[1], own[2],
            own[0] / own[1]))
        if len(t) <= 8:
            print('        places %s' % ' '.join('(%d,%d)' % (t[i]['x0'], t[i]['y0']) for i in order))

    print('\n== 2. B1, B5, B6 (today): single tile and leave-one-tile-out fits (joint green, green own)')
    for name in ('b5-A', 'b6-A', 'b1-A'):
        t = load(name)['tiles']
        p = shares(t)
        (jg, _), own = fits(t)
        print('%s all: joint %.3f, green own %.3f, red own %.3f, blue own %.3f' % (name, jg, own[1], own[0], own[2]))
        for i in np.argsort(-p):
            (sj, _), so = fits([t[i]])
            rest = [t[k] for k in range(len(t)) if k != i]
            (lj, _), lo = fits(rest)
            print('   tile (%5d,%5d) share %.2f depth %5.1f fr | alone joint %.3f G %.3f R %.3f | without it joint %.3f G %.3f' % (
                t[i]['x0'], t[i]['y0'], p[i], t[i]['focus_p10_p50_p90'][2] - t[i]['focus_p10_p50_p90'][0],
                sj, so[1], so[0], lj, lo[1]))

    print('\n== 3. the null: random 8 of the product stack\'s tiles (40 draws, seed 20261211)')
    t = load('prod-A')['tiles']
    rng = np.random.default_rng(20261211)
    rows = []
    for _ in range(40):
        pick = sorted(rng.choice(len(t), 8, replace=False))
        sub = [t[i] for i in pick]
        (jg, _), own = fits(sub)
        rows.append((neff(shares(sub)), jg, own[1]))
    rows = np.array(rows)
    full = fits(t)
    print('product all: joint %.3f green own %.3f; draws: n_eff median %.2f [min %.2f]; joint 16-84 %% %.3f-%.3f; '
          'green own 16-84 %% %.3f-%.3f' % (full[0][0], full[1][1], np.median(rows[:, 0]), rows[:, 0].min(),
                                            *np.percentile(rows[:, 1], [16, 84]), *np.percentile(rows[:, 2], [16, 84])))
    lo = rows[rows[:, 0] <= np.percentile(rows[:, 0], 25)]
    print('lowest quarter by n_eff (n_eff <= %.2f): joint range %.3f-%.3f, green own %.3f-%.3f' % (
        lo[:, 0].max(), lo[:, 1].min(), lo[:, 1].max(), lo[:, 2].min(), lo[:, 2].max()))
    print('all draws: joint min %.3f max %.3f; relative half 16-84 range %.1f %%' % (
        rows[:, 1].min(), rows[:, 1].max(), 50 * np.subtract(*np.percentile(rows[:, 1], [84, 16])) / full[0][0]))

    print('\n== 5. blend ratio per tile against depth extent, per stack (green, 0.10-0.20 cycles/px)')
    allrows = []
    for name in ('prod-A', 'b1-A', 'b5-A', 'b6-A', 'g-A', 'held-A', 'furn-A', 'dn1-A', 'dn2-A', 'dn3-A', 'dn4-A',
                 'bf-A', 'ld-A', 'sc-A', 'prod-C', 'b5-C', 'b6-C', 'g-C', 'bf-C', 'ld-C', 'sc-C', 'b1-C'):
        v = load(name)
        if v is None:
            continue
        st = STEP[name.split('-')[0]]
        r = np.array([tile_ratio(x) for x in v['tiles']])
        fr = np.array([x['focus_p10_p50_p90'][2] - x['focus_p10_p50_p90'][0] for x in v['tiles']])
        ok = np.isfinite(r)
        for a, b in zip(r[ok], fr[ok]):
            allrows.append((name, st, a, b, b * st))
        if name.endswith('-A'):
            print('%-7s step %2d n %3d  depth frames median %5.1f units median %6.0f  ratio median %.3f  '
                  'share of tiles over 120 units %.2f' % (name, st, ok.sum(), np.median(fr[ok]),
                                                         np.median(fr[ok] * st), np.median(r[ok]),
                                                         float((fr[ok] * st > 120).mean())))
    a = np.array([(x[2], x[3], x[4], x[1]) for x in allrows])
    print('pooled (lane\'s 15 stacks and both arms as far as present): %d tiles' % len(a))
    for lo_, hi_ in ((0, 40), (40, 80), (80, 120), (120, 200), (200, 400), (400, 5000)):
        m = (a[:, 2] >= lo_) & (a[:, 2] < hi_)
        steps = sorted(set(a[m, 3].astype(int)))
        print('  units %4d-%4d n %3d ratio median %.3f; steps present %s' % (lo_, hi_, m.sum(),
                                                                         np.median(a[m, 0]) if m.any() else np.nan,
                                                                         steps))
    for lo_, hi_ in ((0, 4), (4, 8), (8, 12), (12, 20), (20, 40), (40, 400)):
        m = (a[:, 1] >= lo_) & (a[:, 1] < hi_)
        print('  frames %3d-%3d n %3d ratio median %.3f; steps present %s' % (
            lo_, hi_, m.sum(), np.median(a[m, 0]) if m.any() else np.nan, sorted(set(a[m, 3].astype(int)))))
    print('  ratio by step (all tiles): %s' % ', '.join(
        'step %d: n %d median %.3f, units median %.0f' % (s, (a[:, 3] == s).sum(), np.median(a[a[:, 3] == s, 0]),
                                                          np.median(a[a[:, 3] == s, 2]))
        for s in sorted(set(a[:, 3].astype(int)))))


if __name__ == '__main__':
    main()
