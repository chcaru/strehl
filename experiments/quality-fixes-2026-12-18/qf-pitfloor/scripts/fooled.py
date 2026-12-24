"""Made stacks with a known answer, for the form that takes the last clamp's lower end from planes near the coarse depth.    python -B fooled.py    on the card, under render.py cmd

Light, spread and noise as made.py (same assumptions). Light only adds, so the known answer is every layer sharp, added up; nothing hides anything, so a DARK hair in front of skin
cannot be made this way.
  pit         a dark dish 20 planes behind a bright broken ridge (made.py's ridge)
  some planes the same, but only planes up to 3 behind the dish exist on that side: few hold the floor
  hair        a thin hair, 3 times the skin's light, 20 planes in front of the skin, no ridge: the coarse depth there is the skin's
  step        skin at two depths, 25 planes apart, with one straight border
  ground      the ridge stands over black ground: no light, no depth of its own
READ THE TWO PIT SCENES WITH answers.py AND rings.py, NOT HERE: this answer holds the ridge as well, sharp, and its tails score as floor, so 'today' reads 0.84 where the floor alone gives
about 0.5. The kept column of 'ground' has no meaning: there is no grain in that answer.
Per scene and arm, in a zone: kept/alike against the answer; error rms and median of (arm - answer), as a share of the skin's light. A positive median is a glow."""
import numpy as np
from scipy.ndimage import gaussian_filter

import cv2
import fold
import made
import stage

N, L = 384, made.LIGHT
rng = np.random.default_rng(3)
g = gaussian_filter(rng.standard_normal((N, N)), .7)
SKIN = (L * (1 + .15 * g / g.std())).clip(0).astype(np.float32)
y, x = np.mgrid[0:N, 0:N]
RIDGE = np.zeros((N, N), np.float32)
RIDGE[80:-80, 175:178] = made.BRIGHT * (np.convolve(np.random.default_rng(5).random(N), np.ones(9) / 9, 'same')[80:-80, None] > .5)
HAIR = np.zeros((N, N), np.float32)
HAIR[60:-60, 190:192] = 2 * L
inn = (np.minimum(np.minimum(x, y), np.minimum(N - 1 - x, N - 1 - y)) > 64)
r = np.abs(x - 176)
SCENES = {'pit': ([(SKIN, 40), (RIDGE, 20)], 61, inn & (r > 8) & (r < 20)), 'some planes': ([(SKIN, 40), (RIDGE, 20)], 44, inn & (r > 8) & (r < 20)),
          'hair, on it': ([(SKIN, 40), (HAIR, 20)], 61, inn & (np.abs(x - 190.5) < 2)), 'hair, beside': ([(SKIN, 40), (HAIR, 20)], 61, inn & (np.abs(x - 190.5) > 3) & (np.abs(x - 190.5) < 12)),
          'step': ([(SKIN * (x < 192), 40), (SKIN * (x >= 192), 15)], 61, inn & (np.abs(x - 191.5) < 12)),
          'ground': ([(SKIN * (x < 176), 20), (RIDGE, 20)], 61, inn & (x > 184) & (x < 200))}
HELD = dict(hold=('depth', 0, 4), floorheld=1)
RCF, F5 = stage.RCF, dict(floor=stage.F5)
ARMS = {'today': {}, 'least held': HELD, 'lead, after': HELD | dict(hold=('lead', 2, 2)), 'least held, 24 off': HELD | dict(hold=('depth', 24, 4)), 'rule cf': RCF, 'cf, least held': RCF | HELD, 'cf + F5': RCF | F5,
        'cf + F5, least held': RCF | F5 | HELD}
done = {}
for name, (layers, n, zone) in SCENES.items():
    key = name.split(',')[0]
    if key not in done:
        def make(j):
            v = sum(cv2.filter2D(a.astype(np.float32), -1, made.disc(made.BETA * abs(j - d), made.SOFT), borderType=cv2.BORDER_REFLECT) for a, d in layers)
            var = made.A * v + made.B
            return np.concatenate([v + np.random.default_rng(1000 + j).standard_normal((12, N, N), np.float32) * np.sqrt(var), var[None]]).astype(np.float32)
        S = fold.Made(make, n, N, N, made.SCALES)
        done[key] = fold.fold(S, ARMS, stage.depth(S) | {'lead': stage.lead(S)})[0]
    truth = sum(gaussian_filter(a.astype(np.float64), .7) for a, _ in layers)          # as sharp as the sharpest plane made here
    print(name)
    for a, v in done[key].items():
        u = v[[4, 1, 2, 11]].mean(0).astype(np.float64)
        t, b = stage.band(truth + 1)[zone], stage.band(u + 1)[zone]
        e = (u - truth)[zone] / L
        print('  %-22s kept/alike %5.2f/%5.2f   error rms %.3f  median %+.3f' % (a, np.cov(b, t)[0, 1] / t.var(), np.corrcoef(b, t)[0, 1], np.sqrt((e ** 2).mean()), np.median(e)))
np.savez('G:/strehl-work/qf-pitfloor/stage/fooled.npz', **{k + '|' + a: v[[4, 1, 2, 11]].mean(0) for k, o in done.items() for a, v in o.items()})
