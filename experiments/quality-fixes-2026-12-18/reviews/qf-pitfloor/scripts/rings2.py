"""The lane's made pit with the numbers of REAL pits (pits.py) in place of its own.    python -B rings2.py      on the card, under the lock
Uses the lane's own fold.py, stage.py and made.py unchanged (the replay stands within 1 % of the engine at the pits, replay.py), and its scoring: kept of the fold's green against the dish alone.
A scene: planes between rim and floor, rim light over the floor's, rim width px, grain of the floor. One rim, broken along its length, as the lane made it."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-pitfloor/experiments/quality-fixes-2026-12-18/qf-pitfloor/scripts')
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
import fold
import made
import stage

N = made.N
y, x = np.mgrid[0:N, 0:N]
H = dict(floorheld=1)
ARMS = {'today': {}, 'held': H | dict(hold=('depth', 0, 4)), 'held, true depth': H | dict(hold=('dish', 0, 4)), 'haze': stage.RCF, 'haze, held': stage.RCF | H | dict(hold=('depth', 0, 4))}
SCENES = {'the lane\'s near': (20, 100, 3, .15), 'the lane\'s, grain 0.29': (20, 100, 3, .29), 'Cyphogastra P1': (3, 27, 12, .19), 'Cyphogastra P1, bright': (3, 103, 12, .19), 'Cyphogastra P3': (3, 24, 12, .29),
          'Cyphogastra P3, bright': (3, 142, 12, .29), 'beetle P1': (28, 24, 12, .20), 'beetle P1, bright': (28, 108, 12, .20), 'beetle P2': (13, 14, 3, .37), 'beetle P2, bright': (13, 68, 3, .37)}
RINGS = [(12, 20), (20, 30), (30, 45), (45, 70)]
dish = 40
print('%-26s %-18s' % ('scene', 'arm') + ' '.join('%-11s' % ('%d to %d px' % q) for q in RINGS))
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
    maps = stage.depth(S) | {'dish': fold.torch.full((N, N), float(dish), device=fold.DEV)}
    got = fold.fold(S, ARMS, maps)[0]
    D = maps['depth'].cpu().numpy()
    r = np.maximum(np.abs(x - 175.5) - width / 2 + 1.5, 0)
    Z = [(np.abs(y - N / 2) < 100) & (x > 64) & (x < N - 64) & (r > p) & (r <= q) for p, q in RINGS]
    B = stage.band(cv2.filter2D(flat, -1, made.disc(0, made.SOFT), borderType=cv2.BORDER_REFLECT).astype(np.float64))
    print('%-26s %-18s' % (name, 'depth: median, right') + ' '.join('%-11s' % ('%.0f, %.2f' % (np.median(D[z]), (np.abs(D[z] - dish) <= 4).mean())) for z in Z))
    for k, v in got.items():
        u = stage.band(v[[4, 1, 2, 11]].mean(0).astype(np.float64) + 1)
        print('%-26s %-18s' % ('', k) + ' '.join('%-11s' % ('%.2f/%.2f' % (np.cov(u[z], B[z])[0, 1] / B[z].var(), np.corrcoef(u[z], B[z])[0, 1])) for z in Z))
