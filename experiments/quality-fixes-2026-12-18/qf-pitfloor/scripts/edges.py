"""Which stage draws the edges.    python -B edges.py <tag> [d]      on the card, under render.py cmd

INVENTED EDGES: px of the dark part of a 96 px window where today's fold has a step that the captured planes round the right one do not have. Step = slope of the green light (Gauss
1.5 px) over the local light (Gauss 6 px). Excess = today's step less the greatest step within 2 px in the mean of the five planes round the right one. The 3 % of the px with the most
excess, and 0.02 a px at least, are the invented edges. Two questions are put to them.
WHERE they lie: the share of them within 2 px of the borders of a map, over the share of all dark px that lie so. The same with the map moved by 16 px, the placebo, must read about 1.
WHAT removes them: the excess left at the same px when one thing in the fold is changed, as a share of today's; and how many px of the window pass today's bar in that arm.
The right plane is the referee's (stage.py). It chooses the comparison picture only; no arm but 'truth' reads it."""
import json
import sys

import numpy as np
import torch
from scipy.ndimage import binary_dilation, gaussian_filter, maximum_filter

import fold
import stage

RCF, F, D = stage.RCF, stage.FL, stage.D
ARMS = {'today': {}, 'gate off': dict(gate=0), 'lift off': dict(lift=0), 'round': dict(k='round'), 'p half': dict(p=.5), 'roll 16': dict(roll=16), 'no last clamp': dict(clamp=0),
        'clamp near depth': dict(hold=('depth', 0, 4)), 'least held': dict(hold=('depth', 0, 4), floorheld=1), 'fall': dict(fall=1e-12), 'rule cf': RCF, 'depth 01': RCF | D(0), 'depth 01, 24 off': RCF | D(24),
        'rule cf + floor': RCF | dict(floor=F), 'rule cf + floor, clamp near': RCF | dict(floor=F, hold=('depth', 0, 4)), 'truth all': stage.T(*range(8))}
H = 48


def slope(u, light):
    v = gaussian_filter(u, 1.5)
    gy, gx = np.gradient(v)
    return np.hypot(gx, gy) / light


def change(m, by):
    """px of a level-0 map where a neighbour differs by more than `by`."""
    o = np.zeros(m.shape, bool)
    for ax in (0, 1):
        d = np.abs(np.diff(m.astype(np.int32), axis=ax)) > by
        o |= np.pad(d, [(0, 1) if a == ax else (0, 0) for a in (0, 1)]) | np.pad(d, [(1, 0) if a == ax else (0, 0) for a in (0, 1)])
    return o


def main(tag, shift=5):
    S = fold.opened(tag)
    j = json.load(open('G:/strehl-work/qf-pitfloor/stage/%s-depth.json' % tag))
    here, best = {q: v for q, v in j['here'].items() if min(v) > H + 8 and v[0] < 2 * S.h - H - 8 and v[1] < 2 * S.w - H - 8}, j['best']
    Y, X = np.mgrid[0:S.h, 0:S.w]
    d = np.stack([np.hypot(Y - y / 2, X - x / 2) for y, x in here.values()]).argmin(0)
    maps = {'truth': torch.from_numpy(np.array([best[q] + .5 for q in here], np.float32)[d]).cuda()} | stage.depth(S)
    clip, took = {}, {}
    out, _ = fold.fold(S, ARMS, maps, clip=clip, took=took)
    g = {n: fold.picture(v, 1) for n, v in out.items()}
    M = fold.Moved(S, shift)
    g['grid moved'] = np.pad(fold.picture(fold.fold(M, {'a': {}})[0]['a'], 1), ((2 * shift, 0), (2 * shift, 0)))
    big = lambda m, k=0: np.kron(m, np.ones((2 ** (k + 1),) * 2, m.dtype))[:2 * S.h, :2 * S.w]      # noqa: E731
    cl = (clip['today'] < 0).sum(2) >= 2
    B = {'clamped area': change(cl, 0), 'least plane, clamped': change(clip['least'][..., 0], 3) & cl, 'no evidence, scale 0': change(took['today'][0][0] < 0, 0)}
    B = {n: big(b) for n, b in B.items()}
    for k in range(7):
        B['winner, scale %d' % k] = change(big(took['today'][k][0], k), 8)
    np.savez('G:/strehl-work/qf-pitfloor/stage/%s-edgemaps.npz' % tag, clamped=cl, least=clip['least'], **{'took%d' % k: took['today'][k][0] for k in range(8)})
    np.savez('G:/strehl-work/qf-pitfloor/stage/%s-edgearms.npz' % tag, **g)
    print('%s: invented edges; excess step a px, today: median over them' % tag)
    where, left = {}, {}
    for q, (y, x) in here.items():
        c = np.s_[y - H:y + H, x - H:x + H]
        c2 = np.s_[y - H - 20:y + H + 20, x - H - 20:x + H + 20]
        inn = np.s_[20:-20, 20:-20]
        ref = np.mean([fold.picture(S.raw(b)[:12], 1)[c2] for b in range(best[q] - 2, best[q] + 3)], 0)
        light = np.maximum(gaussian_filter(g['today'][c2], 6), 4.)
        sr = maximum_filter(slope(ref, np.maximum(gaussian_filter(ref, 6), 4.)), 5)
        ex = {n: (slope(u[c2], light) - sr)[inn] for n, u in g.items()}
        dark = (light < 2 * np.median(light[inn]))[inn]
        e = ex['today']
        bar = max(np.quantile(e[dark], .97), .02)
        inv = dark & (e >= bar)
        print('  %s: %d of %d dark px, bar %.3f, median excess %.3f' % (q, inv.sum(), dark.sum(), bar, np.median(e[inv]) if inv.any() else 0))
        if not inv.any():
            continue
        for n, b in B.items():
            t = []
            for r in (0, 16, -16):
                z = binary_dilation(np.roll(b, r, 1)[c2], iterations=2)[inn]
                t.append((z[inv].mean(), z[dark].mean()))
            where.setdefault(n, {})[q] = t
        for n in ex:
            left.setdefault(n, {})[q] = np.median(ex[n][inv]) / np.median(e[inv]), (ex[n][dark] >= bar).sum() / inv.sum()
    qs = list(next(iter(left.values())))
    print('WHERE: share of the invented edges within 2 px of the map\'s borders / of all dark px (ratio); ratio with the map moved 16 px right, left')
    for n in where:
        print('  %-24s' % n + ' | '.join('%s %.2f/%.2f (%4.1f) %4.1f %4.1f' % (q, *where[n][q][0], *(a / max(b, 1e-3) for a, b in where[n][q])) for q in qs))
    print('WHAT: excess left at the same px, share of today\'s; px over today\'s bar in this arm, share of today\'s count')
    for n in left:
        print('  %-28s' % n + ' | '.join('%s %5.2f %5.2f' % (q, *left[n][q]) for q in qs))


if __name__ == '__main__':
    main(sys.argv[1], *(int(q) for q in sys.argv[2:3]))
