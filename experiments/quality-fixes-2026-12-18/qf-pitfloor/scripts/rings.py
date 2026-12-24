"""How far from a bright rim the lower end held helps or harms, and whether the depth it holds to is the floor's.    python -B rings.py     on the card, under render.py cmd

Ridge scenes of made.py (same assumptions), judged against the dish alone. Rings by distance from the ridge's axis, half-size px. 'depth' is the median of the coarse depth used, and
the share of the ring's px where it lies within 4 planes of the dish. 'held, true depth' is handed the dish's plane: what the form would do if the depth were never wrong.
  near      made.py's ridge, 20 planes in front
  far       40 planes in front: the spread light reaches twice as far
  faint     20 planes in front, a tenth of the light
  two       ridges on both sides, 40 planes in front, 60 px apart: a pit"""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

import fold
import made
import stage

N = made.N
y, x = np.mgrid[0:N, 0:N]
HELD = dict(floorheld=1)
ARMS = {'today': {}, 'least held': HELD | dict(hold=('depth', 0, 4)), 'lead, after': HELD | dict(hold=('lead', 2, 2)), 'held, true depth': HELD | dict(hold=('dish', 0, 4)), 'rule cf': stage.RCF,
        'cf, least held': stage.RCF | HELD | dict(hold=('depth', 0, 4)), 'cf + F5': stage.RCF | dict(floor=stage.F5), 'cf + F5, true depth': stage.RCF | dict(floor=stage.F5) | HELD | dict(hold=('dish', 0, 4))}
SCENES = {'near': (40, 20, 1, (176,)), 'far': (50, 10, 1, (176,)), 'faint': (40, 20, .1, (176,)), 'two': (50, 10, 1, (161, 221))}
RINGS = [(8, 12), (12, 20), (20, 30), (30, 45), (45, 70)]


def main():
    skin = made.scene('no ridge')[1](made.DISH)          # the dish as sharp as its own plane shows it
    raw = np.random.default_rng(3)
    g = gaussian_filter(raw.standard_normal((N, N)), .7)
    flat = (made.LIGHT * (1 + .15 * g / g.std())).clip(0).astype(np.float32)
    for name, (dish, ridge, light, at) in SCENES.items():
        glint = np.zeros((N, N), np.float32)
        for q in at:
            glint[80:-80, q - 1:q + 2] = made.BRIGHT * light * (np.convolve(np.random.default_rng(q).random(N), np.ones(9) / 9, 'same')[80:-80, None] > .5)

        def make(j):
            blur = lambda a, d: cv2.filter2D(a, -1, made.disc(made.BETA * abs(j - d), made.SOFT), borderType=cv2.BORDER_REFLECT)      # noqa: E731
            v = blur(flat, dish) + blur(glint, ridge)
            var = made.A * v + made.B
            return np.concatenate([v + np.random.default_rng(1000 + j).standard_normal((12, N, N), np.float32) * np.sqrt(var), var[None]]).astype(np.float32)
        S = fold.Made(make, 61, N, N, made.SCALES)
        maps = stage.depth(S) | {'lead': stage.lead(S), 'dish': fold.torch.full((N, N), float(dish), device=fold.DEV)}
        got = fold.fold(S, ARMS, maps)[0]
        D = maps['depth'].cpu().numpy()
        r = np.min([np.abs(x - q) for q in at], 0)
        Z = [(np.abs(y - N / 2) < 100) & (x > 64) & (x < N - 64) & (r > a) & (r <= b) for a, b in RINGS]
        if name == 'two':
            Z = [z & (x > at[0]) & (x < at[1]) for z in Z]
        Z = [z for z in Z if z.sum() > 500]
        print('%-20s' % name + ' '.join('%-16s' % ('%d to %d px' % q) for q in RINGS[:len(Z)]))
        print('  %-18s' % 'depth, right' + ' '.join('%-16s' % ('%.0f, %.2f' % (np.median(D[z]), (np.abs(D[z] - dish) <= 4).mean())) for z in Z))
        B = stage.band(skin.astype(np.float64))
        for a, v in got.items():
            u = stage.band(v[[4, 1, 2, 11]].mean(0).astype(np.float64) + 1)
            print('  %-18s' % a + ' '.join('%-16s' % ('%.2f/%.2f' % (np.cov(u[z], B[z])[0, 1] / B[z].var(), np.corrcoef(u[z], B[z])[0, 1])) for z in Z))


if __name__ == '__main__':
    main()
