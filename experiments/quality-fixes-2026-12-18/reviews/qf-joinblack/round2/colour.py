"""STREHL_HIGHLIGHT_EDGE=colour written again for this review from highlight-edge.rs `apart` and `held`, held against the engine's own planes; then line R at several misplacements and directions.
    python -B colour.py check | rim"""
import sys
from faint import *


def colour(P, u_too=False):
    L, S = P.exp; (lx, ly), (sx, sy) = P.at; n = P.shape[0]
    own_of = {(dx, dy): c for dx, dy, c in P.sites[:4]}
    memo = {}
    def told(p, c):
        """how far the exposures are apart for colour c at plane p's place"""
        s = P.ratio * pull(S.put[c], sx[p], sy[p])
        if own_of[tuple(P.sites[p][:2])] != c: s = P.ratio * whole(s / P.ratio)
        lo, hi = (np.maximum(most(L.colour[c], lx[p], ly[p], 0, 1, f), 0) for f in (np.minimum, np.maximum))
        l = np.clip(whole(pull(L.put[c], lx[p], ly[p])), lo, hi); s = np.maximum(s, lo)
        top = np.maximum(np.maximum(l, s), 1); d = abs(l - s); power = P.ratio ** 2 * (GAIN * top / P.ratio + READ2)
        a = np.minimum(np.clip((d * d / power - 6.25) / 6, 0, 1), np.clip((d / top - .15) / .15, 0, 1))
        return np.where(ramp(most(L.own[c], lx[p], ly[p], 0, 1)) >= .5, 0, a)
    u = np.zeros(P.shape)
    for p in range(n):
        k = tuple(P.sites[p][:2])
        if k not in memo: memo[k] = np.maximum.reduce([told(q, P.sites[q][2]) for q in range(n) if tuple(P.sites[q][:2]) == k])   # each colour at its own pull: lateral colour is put right plane by plane
        u[p] = memo[k]
    own, al = ramp(P.four_own), ramp(P.four); w = own + (al - own) * u
    long = np.clip(P.long, P.low, P.high); s = np.maximum(P.short, P.low)
    s = np.where((w >= 1) & ~((P.window >= PIN) & (P.four_own < PIN)), s, np.minimum(s, P.high))
    v = np.where(ramp(P.window) > 0, long * (1 - w) + s * w, P.long)
    return (v, u) if u_too else v


if __name__ == '__main__':
    guard()
    if sys.argv[1] == 'check':
        for f, e, k in (('s126', 's126c', 126), ('s95', 's95c', 95), ('c4628c', 'c4628c', 117), ('t4263c', 't4263c', 138)):
            P = Place(f, k); v, u = colour(P, True); g = np.fromfile(OUT / e / ('joined-%d.f32' % k), '<f4').reshape(P.shape)
            on = ramp(P.window) > 0; d = abs(v - g)[on]
            print(e, 'my own form against the engine at the sites it may change: within 1 DN %.4f, most %.1f DN; the rule goes back to all colours (u > 0) at %.2f %% of them' % ((d < 1).mean(), d.max(), 100 * (u[on] > 0).mean()))
            held = on & (P.sixteen_own < BLACK + .75 * FULL); bad = held & (abs(g - P.long) > 4 * noise(P.long))
            print('     failing sites of line C2: %d, of them where it went back to all colours %d, where one of the four is on its own ramp %d, only the long pull held between its four %d' % (bad.sum(), (u[bad] > 0).sum(), ((ramp(P.four_own) > 0) & (u == 0))[bad].sum(), ((u == 0) & (ramp(P.four_own) == 0))[bad].sum()))
    else:
        WB = np.array((.56, 1, .39)); ways = {'today': lambda P: P.today(), 'round 1': lambda P: P.mend(), 'own clip': lambda P: P.mend(own=True), 'colour': colour}
        for tops in ((1.5, 3), (3, 6), (4, 12)):
            for r0 in (0, .25, .5, .75, 1.):
                out = {k: [] for k in ways}
                for a in ((0,) if not r0 else (0, 1.1, 2.5, 4.)):
                    for s in range(24):
                        r = np.random.default_rng(700 + s); P = Made(700 + s, tuple(WB), 15871 * r.uniform(*tops), r.uniform(1, 3), r.uniform(.25, .8), lost=(r0 * np.cos(a), r0 * np.sin(a)), ground=80.)
                        t = P.lay(P.true) / WB; at = P.lay((ramp(P.window) > 0) * 1.).max(2) > 0
                        for k, g in ways.items():
                            v = P.lay(g(P)) / WB; e = ((v[..., (0, 2)] - v[..., (1,)]) - (t[..., (0, 2)] - t[..., (1,)]))[at] / np.maximum(t[at].mean(1, keepdims=True), 300)
                            out[k].append((np.sqrt((e ** 2).mean()), a))
                print('top %g to %g clips, %.2f px out of place: rim' % (*tops, r0), {k: '%.3f' % np.mean([x[0] for x in v]) for k, v in out.items()}, '| colour by direction', [round(float(np.mean([x[0] for x in out['colour'] if x[1] == a])), 3) for a in sorted({x[1] for x in out['colour']})], '| made glints over 0.08: %.0f %%' % (100 * np.mean([x[0] > .08 for x in out['colour']])), flush=True)
    print('peak %.2f' % guard.peak)
