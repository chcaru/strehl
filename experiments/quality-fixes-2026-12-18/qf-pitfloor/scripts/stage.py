"""Which stage loses the grain and makes the edges.    python -B stage.py <dump tag> <set> [half]     on the card, under render.py cmd

Prints, for each named place in the rectangle, the share of the planes' own grain kept (kept.py's figure, here from the dumped planes, so in the fold's own geometry)
for the device's fold as it left the card, for the finished masters, and for each arm of the replay; and the share of the weight at each level within 4 planes
of the right one. Saves the arms' pictures to G:/strehl-work/qf-pitfloor/stage/<tag>-<set>.npz.
"""
import json
import sys

import numpy as np
import tifffile
import torch
from scipy.ndimage import binary_dilation, gaussian_filter, median_filter
import torch.nn.functional as TF

import fold
import look
from raws import PLACES

T = lambda *k: dict(only={q: ('truth', 0, 2) for q in k})      # noqa: E731
RCF, FL, F5 = dict(rule='cf'), (.03, 2, 4), (.03, 2, (2, 3, 4))
D = lambda shift, reach=2, how='only': {how: {q: ('depth', shift, reach) for q in (0, 1)}}      # noqa: E731
SETS = {
    'first': {'today': {}, 'gate off': dict(gate=0), 'clamp off': dict(clamp=0), 'lift off': dict(lift=0), 'own energy': dict(pool=0), 'rule cf': RCF,
              'truth 0': T(0), 'truth 1': T(1), 'truth 01': T(0, 1), 'truth 2+': T(*range(2, 8)), 'truth all': T(*range(8)), 'truth 0-2': T(0, 1, 2),
              'wrong 01': dict(only={q: ('truth', 24, 2) for q in (0, 1)})},
    'edges': {'today': {}, 'round': dict(k='round'), 'b3': dict(k='b3'), 'box9': dict(k='box9'), 'p half': dict(p=.5), 'p quarter': dict(p=.25), 'roll 16': dict(roll=16),
              'clamp off': dict(clamp=0), 'rule cf': RCF, 'rule cf clamp off': RCF | dict(clamp=0), 'fall': dict(fall=1e-12)},
    'floors': {'today': {}, 'rule cf': RCF, 'floor': dict(floor=FL), 'F5': dict(floor=F5), 'rule cf + floor': RCF | dict(floor=FL), 'rule cf + F5': RCF | dict(floor=F5), 'rule + F5': dict(rule='exact', floor=F5),
               'fall': dict(fall=1e-12), 'rule cf + fall': RCF | dict(fall=1e-12), 'rule cf + F5 + fall': RCF | dict(floor=F5, fall=1e-12), 'rule cf from 0': RCF | dict(low=0)},
    # the independent oracle: under the rule, scales 0 and 1 from the depth the coarse scales agree on; its placebos; and the narrower forms of the floor
    'depth': {'today': {}, 'rule cf': RCF, 'depth 01': RCF | D(0), 'depth 01, 8 off': RCF | D(8), 'depth 01, -8 off': RCF | D(-8), 'depth 01, 24 off': RCF | D(24), 'near 4': RCF | D(0, 4, 'near'),
              'near 8': RCF | D(0, 8, 'near'), 'rule cf + floor': RCF | dict(floor=FL), 'rule cf + F5': RCF | dict(floor=F5), 'floor far 8': RCF | dict(floor=FL, far=('depth', 8)),
              'F5 far 8': RCF | dict(floor=F5, far=('depth', 8)), 'floor far 8 off 24': RCF | dict(floor=FL, far=('depth24', 8))}}


def depth(S):
    """The depth the coarse scales agree on: under the haze rule, the plane with the most weight at scale 4 (32 picture px a sample), median of 3 x 3 samples, brought to
    level 0 by straight lines. It reads the program's own evidence and never the referee. And the fine scales' own winners."""
    t = {}
    fold.fold(S, {'a': RCF, 'b': {}}, took=t)
    m = median_filter(t['a'][4][0].astype(np.float32), 3)
    m = TF.interpolate(torch.from_numpy(m)[None, None], scale_factor=16, mode='bilinear', align_corners=False)[0, 0][:S.h, :S.w].to(fold.DEV)
    return {'depth': m, 'depth24': (m + 24) % S.n, 'win0': torch.from_numpy(t['b'][0][0].astype(np.float32)).to(fold.DEV),
            'win1': torch.from_numpy(t['b'][1][0].astype(np.float32)).to(fold.DEV).repeat_interleave(2, 0).repeat_interleave(2, 1)[:S.h, :S.w]}


def lead(S, k=4):
    """A depth the fold could keep as it goes: at each level-0 px the plane whose rule evidence at scale k, brought up by straight lines, is the greatest so far. One number and one
    evidence a px, no filter, no second pass."""
    best = at = None
    for j in range(S.n):
        e = fold.Plane(S, j).chain(RCF)[k]
        e = TF.interpolate(e[None, None], scale_factor=2 ** k, mode='bilinear', align_corners=False)[0, 0][:S.h, :S.w]
        if best is None:
            best, at = e.clone(), torch.zeros_like(e)
        m = e > best
        best[m], at[m] = e[m], float(j)
    return at


def band(v):
    lo = gaussian_filter(v, 3)
    return (gaussian_filter(v, .8) - lo) / np.maximum(lo, 1e-6)


def main(tag, name, half=24):
    S = fold.opened(tag)
    animal = tag[:2]
    here = {}
    for q, (ux, uy) in PLACES[animal].items():
        x, y = 9503 - uy - 2 * S.x, ux - 2 * S.y          # picture px inside the rectangle
        if half + 40 < x < 2 * S.w - half - 40 and half + 40 < y < 2 * S.h - half - 40:
            here[q] = (y, x)
    # the right plane: the largest covariance of the fine band between neighbours, on the green picture
    H = half + 12
    cut = lambda g, q: g[here[q][0] - H:here[q][0] + H, here[q][1] - H:here[q][1] + H].astype(np.float64)      # noqa: E731
    W = {q: [] for q in here}
    raw = {q: [] for q in here}
    for j in range(S.n):
        g = fold.picture(S.raw(j)[:12], 1)
        for q in here:
            raw[q].append(cut(g, q))
            W[q].append(band(raw[q][-1]))
    best, mask, c0 = {}, {}, {}
    cov = lambda a, b, m: float(((a[m] - a[m].mean()) * (b[m] - b[m].mean())).mean())      # noqa: E731
    inner = np.zeros((2 * H, 2 * H), bool)
    inner[12:-12, 12:-12] = True
    for q in here:
        def msk(j):
            lo = gaussian_filter(raw[q][j], 3)
            return inner & ~binary_dilation(lo > 2 * np.median(lo[inner]), iterations=4)
        c = [cov(W[q][j], W[q][j + 1], msk(j)) for j in range(S.n - 1)]
        best[q] = int(np.argmax(c))
        mask[q], c0[q] = msk(best[q]), max(c)
    Y, X = np.mgrid[0:S.h, 0:S.w]
    d = np.stack([np.hypot(Y - y / 2, X - x / 2) for y, x in here.values()]).argmin(0)
    truth = torch.from_numpy(np.array([best[q] + .5 for q in here], np.float32)[d]).to(fold.DEV)
    arms = SETS[name]
    watch = {q: (y // 2, x // 2, half // 2) for q, (y, x) in here.items()}
    maps = {'truth': truth} | (depth(S) if name == 'depth' else {})
    clip = {}
    out, seen = fold.fold(S, arms, maps, watch, clip=clip)
    if name == 'depth':
        print('depth the coarse scales agree on, at the places:', {q: round(float(maps['depth'][y // 2, x // 2]), 1) for q, (y, x) in here.items()}, 'the referee takes', best)
    dev = fold.picture(S.device())
    g = {'device': dev[1]} | {n: fold.picture(v)[1] for n, v in out.items()}
    d = np.abs(g['today'] - g['device'])[64:-64, 64:-64]
    print(tag, 'replay against the device, green, DN: median %.3f, 99 %% %.2f, most %.1f' % (np.median(d), np.percentile(d, 99), d.max()))
    res = {}
    kept = lambda u, q: cov(band(cut(u, q)), W[q][best[q]], mask[q]) / c0[q]      # noqa: E731
    alike = lambda u, q: cov(band(cut(u, q)), W[q][best[q]], mask[q]) / np.sqrt(max(cov(band(cut(u, q)), band(cut(u, q)), mask[q]), 1e-30) * c0[q])      # noqa: E731
    masters = {}
    for arm in {'cy': ('ci', 'cf'), 'be': ('bi', 'bf')}[animal]:
        m = tifffile.memmap(look.path(arm), mode='r')
        masters['master ' + arm] = np.asarray(m[2 * S.y:2 * (S.y + S.h), 2 * S.x:2 * (S.x + S.w), 1])
    print('%-22s' % 'kept/alike' + ' '.join('%6s@%3d' % (q, best[q]) for q in here))
    print('%-22s' % 'a copy of one plane' + ' '.join('%5.2f/%4.2f' % (1, cov(W[q][best[q] + 1], W[q][best[q]], mask[q]) / np.sqrt(cov(W[q][best[q] + 1], W[q][best[q] + 1], mask[q]) * c0[q])) for q in here))
    for n, u in (g | masters).items():
        res[n] = [round(kept(u, q), 3) for q in here]
        print('%-22s' % n + ' '.join('%5.2f/%4.2f' % (v, alike(u, q)) for v, q in zip(res[n], here)))
    print('share of the px in the 48 px window that the last clamp set, to the least / to the greatest of all planes')
    for n in out:
        c = {q: clip[n][y // 2 - half // 2:y // 2 + half // 2, x // 2 - half // 2:x // 2 + half // 2] for q, (y, x) in here.items()}
        print('%-22s' % n + ' '.join(' %.2f/%.2f' % ((v < 0).mean(), (v > 0).mean()) for v in c.values()))
    print('levels 0 to 7: share of the weight within 4 planes of the right one / on other planes / share of the px where no plane has any (the mean of all planes is taken)')
    shown = set()
    for n in out:
        for q in here:
            w = [seen[n][q, k] for k in range(8)]
            c = [v[max(best[q] - 4, 0):best[q] + 6].sum() for v in w]
            line = ' '.join('%.2f/%.2f/%.2f' % (z, v.sum() - z, 1 - v.sum()) for z, v in zip(c, w)) + '   most: ' + ' '.join('%3d' % v.argmax() for v in w)
            if (q, line) not in shown:
                print('  %-20s %s  %s' % (n, q, line))
            shown.add((q, line))
    o = fold.pathlib.Path('G:/strehl-work/qf-pitfloor/stage')
    o.mkdir(exist_ok=True)
    np.savez(o / ('%s-%s.npz' % (tag, name)), **{n: v.astype(np.float32) for n, v in ({'device': dev} | {n: fold.picture(v) for n, v in out.items()}).items()})
    json.dump(dict(best=best, here=here, kept=res), open(o / ('%s-%s.json' % (tag, name)), 'w'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 24)
