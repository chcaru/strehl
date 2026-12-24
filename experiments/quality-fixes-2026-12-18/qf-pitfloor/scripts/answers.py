"""Which answer is a made pit judged against?    python -B answers.py     light: reads the saved arms of made.py and fooled.py

  sharp   the scene with every layer sharp. The true answer: no glow of the ridge
  plane   the plane that holds the dish, without noise. Real captures offer only this one, and it holds the ridge's glow too
  dish    the dish alone
Three zones by distance from the ridge, and the referee's own mask (px whose surround is over twice the zone's median, widened by 4 px, are left out). kept/alike, and the zone's median light over the dish's.
"""
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

import made
from stage import band

N = made.N
y, x = np.mgrid[0:N, 0:N]
r, inn = np.abs(x - 176), np.zeros((N, N), bool)
inn[84:-84, 64:-64] = True
ZONES = {'8 to 20': (8, 20), '8 to 12': (8, 12), '12 to 20': (12, 20)}


def judge(name, arms, answers):
    print('%-26s' % name + ' '.join('%-26s' % ('%s, %s' % (z, a)) for z in ZONES for a in answers))
    for n, u in arms.items():
        s = []
        for lo, hi in ZONES.values():
            for t in answers.values():
                m = inn & (r > lo) & (r < hi)
                q = gaussian_filter(t, 3)
                m &= ~binary_dilation(m & (q > 2 * np.median(q[m])), iterations=4)
                a, b = band(u.astype(np.float64))[m], band(t)[m]
                s.append('%-26s' % ('%.2f/%.2f %.2f (%d)' % (np.cov(a, b)[0, 1] / b.var(), np.corrcoef(a, b)[0, 1], np.median(u[m]) / made.LIGHT, m.sum())))
        print('  %-24s' % n + ' '.join(s))


def main():
    P = 'G:/strehl-work/qf-pitfloor/stage/'
    M, F = np.load(P + 'made-floors.npz'), np.load(P + 'fooled.npz')
    for kind in ('no ridge', 'ridge', 'hard'):
        _, clean, _ = made.scene(kind)
        only = made.scene('no ridge')[1](made.DISH).astype(np.float64)
        plane = clean(made.DISH).astype(np.float64)
        answers = dict(plane=plane, dish=only)
        judge('made.py ' + kind, {k.split('|')[1]: M[k] for k in M.files if k.split('|')[0] == kind and k.split('|')[1] in ('today', 'rule cf', 'dish 01', 'dish all')}, answers)
    print()
    import fooled_scene
    plane, dish = fooled_scene.answers()
    judge('fooled.py pit', {k.split('|')[1]: F[k] for k in F.files if k.startswith('pit|')}, dict(plane=plane, dish=dish))


if __name__ == '__main__':
    main()
