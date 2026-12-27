"""How far should the mask reach round a smeared glint? python -B reach.py     the choice of LIT and EDGE, on the three kept windows"""
from base import *
import mask as M

NAMED = {'scarab-3': [(3185, 2300, 20), (3832, 2517, 20), (4267, 2700, 30), (3471, 2563, 20), (3972, 2460, 20)], 'scarab-1': [(4328, 5297, 20), (4520, 4609, 20)], 'scarab-2': [(2162, 3120, 20)]}
root = lambda v: np.sqrt(np.clip(v, 0, 1))
for name in NAMED:
    w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape
    on = np.load(G / 'out' / f'{ON}-{name}.npy'); cure = strip(MASTER['cure'], y0, x0, h, wd); d = blur(np.abs(root(on) - root(cure)).max(2), .7)
    for lit, edge, grow in ((.25, 2, 16), (.12, 2, 16), (.12, 3, 16), (.06, 3, 16), (.06, 3, 24), (.03, 4, 24)):
        M.LIT, M.EDGE, M.GROW = lit, edge, grow; m = M.rule(on, cure); e = (m > .3) & (m < .7); near = (cv2.dilate((m > .5).astype(np.uint8), M.disc(6)) > 0) & (m < .02)
        print(f'{name} LIT {lit} EDGE {edge} GROW {grow}: covers {m.mean():.2%}; the two part on the edge {np.median(d[e]):.3f}, 9 of 10 under {np.quantile(d[e], .9):.3f}; just outside {np.median(d[near]):.3f}, {np.quantile(d[near], .9):.3f}; '
              + 'named places ' + ' '.join(f'{m[y - y0 - r:y - y0 + r, x - x0 - r:x - x0 + r].mean():.1%}' for x, y, r in NAMED[name]))
