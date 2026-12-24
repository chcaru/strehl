"""The guards' tables from what guards.py wrote.   python -B stsum.py <folder> <guard|guardx|...> <tag> ...      light

Classes, textured blocks 192 px inside the rectangle: `fails`: the default keeps under 0.6 of the texture; `holds`: over 0.8. `stays`: the share of the rule's drop in E on `fails` that the arm
keeps. `further`: of the blocks that hold, those that move by over 0.5 DN rms and 3 % and end further off (light by over 2 points or E by over 0.05).
False light: blocks (all, textured or not, inside) whose light is over 1.5 times the greatest of the near planes and by over 10 DN; `new`: not false in the default. lost: under the least of them over 1.5, by over 10 DN."""
import glob
import sys

import numpy as np

d, kind = sys.argv[1:3]
for tag in sys.argv[3:]:
    Z = [dict(np.load(f)) for f in sorted(glob.glob('%s/%s-%s[0-9].npz' % (d, kind, tag)))]
    arms = [k[2:] for k in Z[0] if k.startswith('g ')]
    cat = lambda k: np.concatenate([z[k][z['inner']] for z in Z])  # noqa: E731
    tex, L, k0 = cat('tex'), cat('L'), cat('k default')
    fails, holds = tex & (k0 < .6), tex & (k0 > .8)
    lo, hi = np.concatenate([z['near'][0][z['inner']] for z in Z]), np.concatenate([z['near'][1][z['inner']] for z in Z])
    E0, E1 = np.median(cat('e default')[fails]), np.median(cat('e rule')[fails])
    print('\n%s: %d blocks, textured %d, the default fails %d, holds %d; M at the failing blocks, floors, 10, 50, 90 %%: %s' % (tag, len(tex), tex.sum(), fails.sum(), holds.sum(), np.percentile(cat('M')[fails], [10, 50, 90]).round(1)))
    for a in arms:
        e, f, g, m = (cat('%s %s' % (c, a)) for c in 'efgm')
        far = holds & (m > .5) & (m > .03 * L) & ((np.abs(f) - np.abs(cat('f default')) > .02) | (e - cat('e default') > .05))
        fl, ls = (g > 1.5 * hi) & (g - hi > 10), (g < lo / 1.5) & (lo - g > 10)
        f0 = fl if a == 'default' else f0
        print('   %-24s fails: E %.3f, light off %.1f %%, stays %4.0f %% | holds: further %.2f %% | false light %4d, new %3d, without texture %4d, worst %.1f times | lost %4d' % (
            a, np.median(e[fails]), 100 * np.median(np.abs(f[fails])), 100 * (E0 - np.median(e[fails])) / (E0 - E1), 100 * far.sum() / max(holds.sum(), 1), fl.sum(), (fl & ~f0).sum(), (fl & ~tex).sum(), (g / np.maximum(hi, 1))[fl].max() if fl.any() else 0, ls.sum()))
