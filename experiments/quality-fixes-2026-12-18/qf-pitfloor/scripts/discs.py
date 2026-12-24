"""What wrote the smooth discs round bright crumbs on dark skin, and do the forms help?    python -B discs.py    on the card, under render.py cmd

Crossed light, dark skin of 10 to 30 DN. Windows by window.py; places and their planes from plainskin.py's list (a referee's pair, single frames). Per place, on PLAIN skin only (3 px
surround, mean of 9 planes, under 1.25 times the window's 30 % point, 5 px off anything brighter; window of 48 px):
  written by    share of the px set by the last clamp to the least of all planes / the greatest; today's fold
  scale k       plane with the most weight, median (share of px within 4 planes of the pair; share where no plane has weight and the mean of all is taken)
  depth         the coarse depth the candidate reads, median; share within 4 planes
  arms          kept/alike against the joined planes of the pair, fine band and coarse band, and the light over the pair's own
  colour        red over green, blue over green"""
import json
import sys

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

import choice
import discs_places
import fold
import stage

RCF, F5 = stage.RCF, dict(floor=stage.F5)
L, K = dict(hold=('depth', 0, 4), floorheld=1), dict(hold=('lead', 2, 2), floorheld=1)
ARMS = {'today': {}, 'no last clamp': dict(clamp=0), 'held': L, 'held, 24 off': L | dict(hold=('depth', 24, 4)), 'lead, after': K, 'rule cf': RCF, 'cf, held': RCF | L, 'cf + F5': RCF | F5, 'cf + F5, held': RCF | F5 | L,
        'cf, depth 01': RCF | dict(only={q: ('depth', 0, 2) for q in (0, 1)})}
if 'next' in sys.argv:
    ARMS = choice.SETS['three']
band = lambda v, a, b: ((lo := gaussian_filter(v.astype(np.float64), b)), (gaussian_filter(v.astype(np.float64), a) - lo) / np.maximum(lo, 1e-6))[1]      # noqa: E731
H, save, AT = 36, {}, discs_places.AT
for tag, places in AT.items():
    S = fold.opened(tag)
    maps, clip, took = stage.depth(S) | {'lead': stage.lead(S)}, {}, {}
    out = {n: fold.picture(v) for n, v in fold.fold(S, ARMS, maps, clip=clip, took=took)[0].items()}
    dev = fold.picture(S.device())
    print(tag, 'replay against the program, green DN: median %.3f, 99 %% %.2f' % tuple(np.percentile(np.abs(out['today'][1] - dev[1])[64:-64, 64:-64], [50, 99])))
    D = maps['depth'].cpu().numpy()
    for ux, uy, A, what in places:
        y, x = ux - 2 * S.y, 9503 - uy - 2 * S.x
        c = np.s_[:, y - H:y + H, x - H:x + H]
        P = {j: fold.picture(S.raw(j)[:12])[c] for j in range(A - 4, A + 6)}
        s = gaussian_filter(np.mean([P[j][1] for j in range(A - 4, A + 5)], 0), 3)
        inner = np.zeros(s.shape, bool)
        inner[12:-12, 12:-12] = True
        m = inner & ~binary_dilation(s > 1.25 * np.percentile(s[inner], 30), iterations=5)
        cov = lambda a, b: float(((a[m] - a[m].mean()) * (b[m] - b[m].mean())).mean())      # noqa: E731
        cl = np.zeros((2 * S.h, 2 * S.w), np.int8)
        for i, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
            cl[a::2, b::2] = clip['today'][..., i]
        q = cl[c[1:]][m]
        d = D[y // 2 - H // 2:y // 2 + H // 2, x // 2 - H // 2:x // 2 + H // 2].repeat(2, 0).repeat(2, 1)[:2 * H, :2 * H][m]
        print(' %d,%d %s, pair %d, plain px %d' % (ux, uy, what, A, m.sum()))
        print('   written by the least %.2f, the greatest %.2f | depth %.0f, right %.2f' % ((q < 0).mean(), (q > 0).mean(), np.median(d), (np.abs(d - A - .5) <= 4.5).mean()))
        for arm in ('today', 'rule cf'):
            t = []
            for k in range(6):
                w = took[arm][k][0]
                w = w[(y - H) // 2 >> k:((y + H) // 2 >> k) + 1, (x - H) // 2 >> k:((x + H) // 2 >> k) + 1]
                yy, xx = np.mgrid[y - H:y + H, x - H:x + H]
                w = took[arm][k][0][(yy // 2 >> k).clip(0, took[arm][k][0].shape[0] - 1), (xx // 2 >> k).clip(0, took[arm][k][0].shape[1] - 1)][m]
                t.append('%d: %.0f (%.2f; %.2f)' % (k, np.median(w[w >= 0]) if (w >= 0).any() else -1, (np.abs(w - A - .5) <= 4.5).mean(), (w < 0).mean()))
            print('   scales, %-8s %s' % (arm, '  '.join(t)))
        for n, v in ({'a joined plane': np.pad(P[A + 1], 0)} | out).items():
            u = v if v.shape[1] == 2 * H else v[c]
            r = []
            for f in ((.8, 3), (2, 6)):
                a, b, z = band(P[A][1], *f), band(P[A + 1][1], *f), band(u[1], *f)
                g = max(cov(a, b), 1e-12)
                r.append('%5.2f/%4.2f' % (cov(z, a) / g, cov(z, a) / np.sqrt(cov(z, z) * g)))
            e = [np.median(u[i][m]) for i in range(3)]
            print('   %-16s %s | light %.2f | colour %.2f %.2f' % (n, '  '.join(r), e[1] / np.median(P[A][1][m]), e[0] / e[1], e[2] / e[1]))
    save |= {tag + '|' + n: v.astype(np.float32) for n, v in out.items()}
np.savez('G:/strehl-work/qf-pitfloor/stage/discs%s.npz' % ('-next' if 'next' in sys.argv else ''), **save)
