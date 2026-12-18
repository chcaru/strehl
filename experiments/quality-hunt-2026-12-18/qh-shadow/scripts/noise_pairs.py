"""Lane qh-shadow, tests 1, 2 and 6: noise of k-group averages at one plane, from disjoint pairs of the repeat set.

    python -I noise_pairs.py <truth master> <out.json> <name>@<kA>@<kB>@<A master>@<B master> ...

For each pair (A, B, two masters of disjoint groups of the repeat set, kA and kB groups each, rendered alike), both
are registered onto the truth (reg.fit), then on 64 px tiles of a fixed grid the difference A - B gives the noise:
var_single = P(A - B) / (1/kA + 1/kB), per channel and band. Tiles are classed by the TRUTH's luminance (a level
bin) and by the truth's texture (band power 0.06-0.30 over its level squared), both independent of the noise read.
Reported per class: the median single-group noise power per band, the mean level, the tile count. A control: the
same difference after a deliberate 0.5 px misregistration of B must rise on textured tiles only (the measure can be
fooled by misregistration, in the upward direction, on texture).
"""
import json
import sys

import numpy as np

import reg
import shadow as S

truth = S.master(sys.argv[1])
out = sys.argv[2]
pairs = []
for spec in sys.argv[3:]:
    name, ka, kb, pa, pb = spec.split('@')
    # fields separated by @ (paths hold a drive colon)
    pairs.append((name, int(ka), int(kb), pa, pb))
T = 64
LEVELS = [0.0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 5.0]
grid = [(y, x) for y in range(256, 6336 - 256, 96) for x in range(256, 9504 - 256, 96)]
rng = np.random.default_rng(7)
grid = [grid[i] for i in rng.choice(len(grid), size=min(1800, len(grid)), replace=False)]
res = {}
for name, ka, kb, pa, pb in pairs:
    A, Bm = S.master(pa), S.master(pb)
    fa, fb = reg.fit(truth, A), reg.fit(truth, Bm)
    rows = []
    for (y, x) in grid:
        t = S.crop(truth, y, x, T)
        tl = S.lum(t)
        lev = float(tl.mean())
        tex = S.band_power(tl, 0.06, 0.30) / max(lev, 1e-6) ** 2
        a = reg.aligned_crop(A, fa, y, x, T)
        b = reg.aligned_crop(Bm, fb, y, x, T)
        d = a - b
        r = dict(y=y, x=x, lev=lev, tex=tex)
        for ci, cn in enumerate('RGB'):
            for lo, hi in S.BANDS:
                r['%s%.2f' % (cn, lo)] = S.band_power(d[..., ci], lo, hi) / (1 / ka + 1 / kb)
        # luminance too
        dl = S.lum(d)
        for lo, hi in S.BANDS:
            r['Y%.2f' % lo] = S.band_power(dl, lo, hi) / (1 / ka + 1 / kb)
        # the control: B misregistered by a further 0.5 px across
        dm = S.lum(a) - S.fshift(S.lum(b), 0.0, 0.5)
        for lo, hi in S.BANDS:
            r['M%.2f' % lo] = S.band_power(dm, lo, hi) / (1 / ka + 1 / kb)
        rows.append(r)
    # classes
    tex = np.array([r['tex'] for r in rows])
    tex_cut = np.percentile(tex, [33, 67])
    summ = []
    for i in range(len(LEVELS) - 1):
        for tc, (tlo, thi) in zip(('flat', 'mid', 'rich'), [(0, tex_cut[0]), tex_cut, (tex_cut[1], 1e30)]):
            sel = [r for r in rows if LEVELS[i] <= r['lev'] < LEVELS[i + 1] and tlo <= r['tex'] < thi]
            if len(sel) < 5:
                continue
            e = dict(level_bin=[LEVELS[i], LEVELS[i + 1]], texture=tc, n=len(sel),
                     level=float(np.mean([r['lev'] for r in sel])))
            for k in sel[0]:
                if k[0] in 'RGBYM' and k[1] in '0123456789.':
                    e[k] = float(np.median([r[k] for r in sel]))
            summ.append(e)
    res[name] = dict(kA=ka, kB=kb, A=pa, B=pb, reg_A=fa, reg_B=fb, classes=summ, tex_cut=tex_cut.tolist())
    print(name, 'registration rms', round(fa['rms'], 3), round(fb['rms'], 3), 'shift', fa['mean_shift'],
          fb['mean_shift'], flush=True)
    for e in summ:
        print('  %-9s %-4s n=%4d level %.4f  Y single-group power by band %s | +0.5px %s' % (
            '%.3f-%.3f' % tuple(e['level_bin']), e['texture'], e['n'], e['level'],
            ' '.join('%.2e' % e['Y%.2f' % lo] for lo, _ in S.BANDS),
            ' '.join('%.2e' % e['M%.2f' % lo] for lo, _ in S.BANDS)), flush=True)
with open(out, 'w') as f:
    json.dump(res, f, indent=1)
