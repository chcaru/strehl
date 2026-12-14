# Run from this folder: python delta_tile_estimate.py
# Review: the lane's usable_tiles_estimate (capture-exposure-rule.rs), replicated, against what the renders planned.
import json, math
def share_above(s, level):
    out = []
    for c in 'rgb':
        pts = [(s['census'][c]['p999'], 1e-3), (s['census'][c]['p9999'], 1e-4), (s['census'][c]['max'], 1e-7)]
        if level <= pts[0][0]: v = pts[0][1]
        elif level > pts[2][0]: v = 0.0
        else:
            j = 0 if level <= pts[1][0] else 1
            (a, sa), (b, sb) = pts[j], pts[j + 1]
            u = (level - a) / (b - a) if b > a else 1.0
            v = 10 ** (math.log10(sa) + u * (math.log10(sb) - math.log10(sa)))
        out.append(v)
    return out
def est(s, t, per=4.0, sites=(136*136/4, 136*136/2, 136*136/4)):
    long = s['shutters']['long_effective_s']
    tiles = s['step']['tiles'] / per
    sh = share_above(s, 0.8 * long / t)
    lam = sum(a * n for a, n in zip(sh, sites))
    return tiles * math.exp(-lam), sh
real = json.load(open('../results/delta/beetle-survey-n3-cw.json'))
fix = json.load(open('C:/strehl-scratch/impl/wt/review-expose/experiments/frontier-impl-2026-12-10/expose-long/results/night5/fixture-beetle-survey.json'))
truth = {1.0: '79-107 planned, 0 hot (A, 32 planes step 9)', 3.2: '83-106 planned, 5-8 hot (B, 15 planes step 20)',
         5.0: '0 planned (D, 8 planes step 20, half span); P depth failed'}
for t100 in (1.0, 3.2, 5.0, 8.0):
    t800 = t100 / 8.0  # the real survey is at ISO 800
    e_r, sh = est(real, t800)
    e_rc, _ = est(real, t800, per=16.0, sites=(136*136, 2*136*136, 136*136))
    e_f, _ = est(fix, t100)
    print('base %.1f s ISO 100 | real survey (ISO 800 %.3f s): lane estimate %.0f, units corrected %.0f, green share %.1e | lane fixture: %.0f | renders: %s'
          % (t100, t800, e_r, e_rc, sh[1], e_f, truth.get(t100, 'no render')))
