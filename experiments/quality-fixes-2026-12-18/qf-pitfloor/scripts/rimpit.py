"""The made pit with the numbers of real pits.    python -B rimpit.py      on the card, under render.py cmd

The scenes, their numbers and the scoring are the review's (its rings2.py, pits.py); the arms are choice.py's. kept/alike of the fold's green against the dish alone, by distance from
the rim, half-size px. A scene: planes between rim and floor, rim light over the floor's, rim width px, grain of the floor. One rim, broken along its length."""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

import choice
import fold
import made
import stage

N, dish = made.N, 40
y, x = np.mgrid[0:N, 0:N]
SCENES = {'Cyphogastra P1': (3, 27, 12, .19), 'Cyphogastra P1, bright': (3, 103, 12, .19), 'Cyphogastra P3, bright': (3, 142, 12, .29), 'beetle P1': (28, 24, 12, .20), 'beetle P1, bright': (28, 108, 12, .20),
          'beetle P2': (13, 14, 3, .37), 'beetle P2, bright': (13, 68, 3, .37)}
RINGS = [(12, 20), (20, 30), (30, 45), (45, 70)]
print('%-26s %-26s' % ('scene', 'arm') + ' '.join('%-11s' % ('%d to %d px' % q) for q in RINGS) + ' | light over the dish')
for name, (gap, times, width, grain) in SCENES.items():
    g = gaussian_filter(np.random.default_rng(3).standard_normal((N, N)), .7)
    flat = (made.LIGHT * (1 + grain * g / g.std())).clip(0).astype(np.float32)
    glint = np.zeros((N, N), np.float32)
    a, b = 176 - width // 2, 176 - width // 2 + width
    glint[80:-80, a:b] = made.LIGHT * times * (np.convolve(np.random.default_rng(176).random(N), np.ones(9) / 9, 'same')[80:-80, None] > .5)

    def make(j):
        blur = lambda q, d: cv2.filter2D(q, -1, made.disc(made.BETA * abs(j - d), made.SOFT), borderType=cv2.BORDER_REFLECT)      # noqa: E731
        v = blur(flat, dish) + blur(glint, dish - gap)
        var = made.A * v + made.B
        return np.concatenate([v + np.random.default_rng(1000 + j).standard_normal((12, N, N), np.float32) * np.sqrt(var), var[None]]).astype(np.float32)
    S = fold.Made(make, 61, N, N, made.SCALES)
    got = fold.fold(S, choice.SETS['three'])[0]
    r = np.maximum(np.abs(x - 175.5) - width / 2 + 1.5, 0)
    Z = [(np.abs(y - N / 2) < 100) & (x > 64) & (x < N - 64) & (r > p) & (r <= q) for p, q in RINGS]
    clean = cv2.filter2D(flat, -1, made.disc(0, made.SOFT), borderType=cv2.BORDER_REFLECT).astype(np.float64)
    B = stage.band(clean)
    own = make(dish)[[4, 1, 2, 11]].mean(0)
    for k, v in {'the dish\'s own plane': None, **got}.items():
        v = own if v is None else v[[4, 1, 2, 11]].mean(0)
        u = stage.band(v.astype(np.float64) + 1)
        print('%-26s %-26s' % (name, k) + ' '.join('%-11s' % ('%.2f/%.2f' % (np.cov(u[z], B[z])[0, 1] / B[z].var(), np.corrcoef(u[z], B[z])[0, 1])) for z in Z)
              + ' | ' + ' '.join('%5.2f' % (np.median(v[z]) / np.median(clean[z])) for z in Z), flush=True)
