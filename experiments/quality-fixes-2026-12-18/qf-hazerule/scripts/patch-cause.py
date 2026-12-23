"""Where the light of one small place comes from, level by level, in the replay: default and the rule.   python -B patch-cause.py <rect> <x> <y> [half width] (picture px)

For each level: what the level adds to the green there (its band brought up to the finest level) in the default and under the rule, the greatest evidence in floors, and the planes
that hold the most weight with their band's value at that place. Then the same with every coefficient taken from the one plane that is sharpest there, and at the level that differs most, the nearest places: the plane with the greatest evidence, the
one with the most weight, and the band's value as chosen and in the one plane. The site lift and the crop's edge are left out, as in the replay.
"""
import sys

import numpy as np
import torch

sys.dont_write_bytecode = True
import rule as U  # noqa: E402

r, x, y = (int(v) for v in sys.argv[1:4])
hw = int(sys.argv[4]) if len(sys.argv) > 4 else 8
X, Y, W, H = U.F.RECTS[r]
cx, cy = x // 2 - X, y // 2 - Y
P = U.load(r)
G = U.F.SLOTS['g']
s0 = np.s_[cy - hw // 2:cy + hw // 2, cx - hw // 2:cx + hw // 2]
III = dict(U.III)
b = {'default': U.bands(P, None, plain=True), 'rule': U.bands(P, III, plain=True)}
shapes = [tuple(P['L%d' % q].shape[2:]) for q in range(2, U.Q.NB + 1)]


def up(v, q):
    for k in range(q - 1, 1, -1):
        v = U.Q.up(v, *shapes[k - 2])
    for f in ('fine1', 'fine0'):
        v = U.Q.up(v, *P[f].shape[1:])
    return v


for n in b:
    print('%-8s green there %.1f DN; clamp %.1f to %.1f' % (n, U.green(U.finish(P, b[n]).numpy())[s0].mean(), P['lo'][G].numpy().mean(0)[s0].mean(), P['hi'][G].numpy().mean(0)[s0].mean()))
for q in range(2, U.Q.NB + 1):
    add = {n: U.green(up(b[n][q - 2], q).numpy())[s0].mean() for n in b}
    py, px = min(cy >> q, shapes[q - 2][0] - 1), min(cx >> q, shapes[q - 2][1] - 1)
    e = P['e0_%d' % q][:, py, px].numpy()
    w = P['W%d' % q].double() if q < U.Q.NB else torch.stack([U.blur64(v) for v in P['W%d' % (q - 1)].double()])
    g = U.factor(P, q, **III)[:, py, px].numpy()
    w = w[:, py, px].numpy()
    L = P['L%d' % q][:, G, py, px].numpy().mean(1)
    print('level %d adds %7.1f in the default, %7.1f under the rule | greatest evidence %.1f floors at plane %d | blend %.2f' % (q, add['default'], add['rule'], e.max() / 2, e.argmax(), P['blend%d' % q][..., py, px].mean()))
    for t, v in (('default', w), ('rule', w * g)):
        v = v / v.sum()
        print('      %-8s %s' % (t, '  '.join('%d: %.2f of %.0f DN' % (j, v[j], L[j]) for j in np.argsort(-v)[:5])))

k = int(P['e0_4'][:, min(cy >> 4, shapes[2][0] - 1), min(cx >> 4, shapes[2][1] - 1)].argmax())
one = [P['L%d' % q][k] for q in range(2, U.Q.NB + 1)]
print('plane %d alone: green %.1f DN' % (k, U.green(U.finish(P, one, clamp=False).numpy())[s0].mean()))
off = {}
for q in range(2, U.Q.NB + 1):
    v = {n: U.green(up(a[q - 2], q).numpy())[s0].mean() for n, a in (('default', b['default']), ('rule', b['rule']), ('one', one))}
    off[q] = abs(v['rule'] - v['one'])
    print('level %d: default %+.1f, rule %+.1f, over the one plane (%.1f)' % (q, v['default'] - v['one'], v['rule'] - v['one'], v['one']))
for q in sorted(off, key=off.get)[-2:]:
    e, g = P['e0_%d' % q].numpy(), U.factor(P, q, **III).numpy()
    w = (P['W%d' % q].double() if q < U.Q.NB else torch.stack([U.blur64(v) for v in P['W%d' % (q - 1)].double()])).numpy()
    print('level %d, places round it: sharpest plane (its floors) > planes with most weight, default / rule, band default / rule / plane %d' % (q, k))
    for py in range(max((cy >> q) - 1, 0), min((cy >> q) + 3, shapes[q - 2][0])):
        o = []
        for px in range((cx >> q) - 1, (cx >> q) + 3):
            t = [int(np.argmax(v[:, py, px])) for v in (w, w * g)]
            o.append('%3d (%5.1f) > %3d / %3d, %5.0f / %5.0f / %5.0f' % (e[:, py, px].argmax(), e[:, py, px].max() / 2, *t, *(U.green(a[q - 2].numpy())[py, px] for a in (b['default'], b['rule'], one))))
        print('   ' + ' | '.join(o))
print('the two places at level 2 to the right: planes with over 0.4 of the greatest evidence, or most weight under the rule')
e, w = P['e0_2'].numpy() / 2, P['W2'].double().numpy()
g = U.factor(P, 2, **III).numpy()
L = P['L2'][:, G].numpy().mean(1)
for dy in (0, 1):
    py, px = (cy >> 2) + dy, (cx >> 2) + 2
    v = w[:, py, px] * g[:, py, px]
    v, n = v / v.sum(), w[:, py, px] / w[:, py, px].sum()
    keep = [j for j in range(len(v)) if e[j, py, px] > .4 * e[:, py, px].max() or v[j] > .05]
    print('  place %d,%d: %s' % ((px * 4 + X) * 2, (py * 4 + Y) * 2, ' | '.join('plane %d: %.2f floors, factor %.2g, share %.3f before, %.2f after, band %.0f' % (j, e[j, py, px], g[j, py, px], n[j], v[j], L[j, py, px]) for j in keep)))
print('green at the patch under other settings (formed after the cause was seen; a diagnosis, not a tuning):')
for name, spec in (('as built', {}), ('r0 0.35', dict(r0=.35)), ('r0 0.65', dict(r0=.65)), ('r0 0.8', dict(r0=.8)), ('ramp 0.35 to 0.7', dict(lo=.35, hi=.7)), ('ramp 1.4 to 2.8', dict(lo=1.4, hi=2.8)), ('ramp 2 to 4', dict(lo=2, hi=4))):
    print('  %-18s %.1f DN' % (name, U.green(U.finish(P, U.bands(P, {**III, **spec}, plain=True)).numpy())[s0].mean()), flush=True)
sh = [np.array(np.memmap(U.Q.D / ('p2-f%03d-r%d.f32' % (j, r)), np.float32, 'r', shape=(13, H, W))[G]).mean(0)[s0].mean() for j in (0, 14, 58, 60, 62, 64, 66)]
print('captured light there, green, planes 0 14 58 60 62 64 66: %s' % ' '.join('%.1f' % v for v in sh))
f1, f0 = (U.green(v.numpy()) for v in (U.Q.up(P['fine1'], *P['fine0'].shape[1:]), P['fine0']))
print('levels 1 and 0, which the rule leaves alone, add there: %+.1f and %+.1f DN' % (f1[s0].mean(), f0[s0].mean()))
c = {j: torch.from_numpy(np.array(np.memmap(U.Q.D / ('p2-f%03d-r%d.f32' % (j, r)), np.float32, 'r', shape=(13, H, W))[G]).mean(0))[None] for j in (0, 14, 17, 60, 61, 62, 63)}
for j, v in c.items():
    a = U.Q.blur5(v, 2)
    d = U.Q.blur5(a, 2)
    l1 = U.Q.up(a - U.Q.up(d, *a.shape[1:]), H, W)[0].numpy()
    l0 = (v - U.Q.up(a, H, W))[0].numpy()
    print('   plane %2d alone at levels 1 and 0: %+.1f and %+.1f DN' % (j, l1[s0].mean(), l0[s0].mean()))
