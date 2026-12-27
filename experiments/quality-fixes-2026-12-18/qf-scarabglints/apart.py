"""How far `on` with `whole` parts from `on` alone in the px that the mask takes, and where most: python -B apart.py <window> ...    finished light"""
from base import *
import mask as M

root = lambda v: np.sqrt(np.clip(v, 0, 1))
for name in sys.argv[1:]:
    w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; a, b = (np.load(G / 'out' / f'{k}-{name}.npy') for k in ('on', 'both2')); c = strip(MASTER['cure'], y0, x0, h, wd); m = M.rule(b, c) > .5
    d = np.abs(root(a) - root(b)).max(2); far = ~(cv2.dilate(m.astype(np.uint8), M.disc(24)) > 0); print(f'## {name}: in the mask they part by over .02 in the root of the light in {np.mean(d[m] > .02):.2%} of the px, by over .05 in {np.mean(d[m] > .05):.2%}; most {d[m].max():.2f}. Far from it: {np.mean(d[far] > .02):.2%}, {np.mean(d[far] > .05):.2%}')
    q = blur(np.where(m, d, 0), 4); top = []
    for _ in range(5):
        i, j = np.unravel_index(q.argmax(), q.shape); top.append(f'{j + x0},{i + y0} ({q[i, j]:.3f})'); q[max(0, i - 60):i + 60, max(0, j - 60):j + 60] = 0
    print('   most, in the mask:', '; '.join(top)); q = blur(np.where(far, d, 0), 4); i, j = np.unravel_index(q.argmax(), q.shape); print(f'   most outside: {j + x0},{i + y0}', flush=True)
