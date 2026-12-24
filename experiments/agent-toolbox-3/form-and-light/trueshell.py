"""The same chosen light on three reliefs: none, guessed from the picture, and measured in the stack itself.

    python trueshell.py fit     where the dump's rectangle lies, and its depth on cells of 4 merge px  -> DATA/true.npz
    python trueshell.py         -> out/true.jpg (the rectangle at 1/2), out/true-crop-*.png (native 400 px)

Measured relief: for every cell of 4 merge px (8 master px) the centroid of its curve of focus over the 131 placed planes, weighted by how sharp the peak is."""
import sys

import numpy as np
from scipy import ndimage as nd

import jewel as J
from kit import DATA, OUT, cv2, picture, row, save, show, small
from relief_tools import curve, depth, D
from scene import Scene

S = 4
if 'fit' in sys.argv:
    c = curve(S)
    z, k = depth(c, np.arange(131.))
    t = np.fromfile(D + 'finish3-r1.f32', np.float32).reshape(12, 1024, 1024)[[1, 2, 4, 11]].mean(0)
    P = np.rot90(picture('st', 2), -1)[..., 1].astype(np.float32)      # as the sensor saw it, merge px
    f = lambda a: cv2.resize(np.log2(np.maximum(a, np.percentile(a, 20))).astype(np.float32), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)      # noqa: E731
    r = cv2.matchTemplate(f(P), f(t)[8:-8, 8:-8], cv2.TM_CCOEFF_NORMED)
    _, best, _, at = cv2.minMaxLoc(r)
    x, y = at[0] * 4 - 32, at[1] * 4 - 32
    q = np.load(f'{DATA}/st-d.npy')[0][y // 8:y // 8 + 128, x // 8:x // 8 + 128]
    b = z.reshape(128, 2, 128, 2).mean((1, 3))
    print('rectangle at', x, y, 'match', round(best, 3), 'picture', P.shape, 'median depth less the page', np.median(b - q), 'correlation', np.corrcoef(b.ravel(), q.ravel())[0, 1])
    np.savez(f'{DATA}/true.npz', z=z, k=k, x=x, y=y, h=P.shape[0], w=P.shape[1])
    sys.exit()

T = np.load(f'{DATA}/true.npz')
x, y, H, W = (int(T[a]) for a in 'xyhw')
s = J.beetle()
# the rectangle upright: rot90 once, anticlockwise: (row, col) -> (W - 1 - col, row)
X, Yy = 2 * y, 2 * (W - x - 1024)
z = np.rot90(T['z'], 1) * 1.85 * 16                            # master px of height
w = np.clip((np.rot90(T['k'], 1) - 3) / 10, 0, 1)
w = w * (np.abs(z - nd.median_filter(z, 9)) < 12)              # a cell far from its neighbours has no vote
g = lambda a, r: nd.gaussian_filter(a, r)                       # noqa: E731
zs = g(z * w, 1.0) / np.maximum(g(w, 1.0), 1e-3)
fine = (zs - g(z * w, 10) / np.maximum(g(w, 10), 1e-3)) * np.clip(g(w, 1.0) * 4, 0, 1)


class True_(Scene):
    def facing(self, s=2.0, grain=0.0):
        if grain != 'stack':
            return Scene.facing(self, s, grain)
        n = Scene.facing(self, s, 0)
        n = n / np.maximum(n[..., 2:], .12)
        yy, xx = np.mgrid[:self.shape[0], :self.shape[1]].astype(np.float32)
        at = lambda a: cv2.remap(a.astype(np.float32), ((xx + .5) * self.level + self.rect[0] - X) / 8 - .5, ((yy + .5) * self.level + self.rect[1] - Yy) / 8 - .5,      # noqa: E731
                                 cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        gy, gx = np.gradient(fine, 8.0)
        n = np.stack([n[..., 0] - at(gx), n[..., 1] - at(gy), np.ones(self.shape, np.float32)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


s.__class__ = True_


def arms(s):
    k, q = s.matte(), J.shell(s)
    c = J.calm(s, q)
    return [s.light * k] + [(c + J.sheen(s, q, J.WIDE, p, x, t)) * k for t, x, p in ((0, .5, .05), (.45, .5, .05), ('stack', .5, .05), ('stack', 0, .05))]


if __name__ == '__main__':
    print('upright rectangle', X, Yy, 'fine relief sd (master px)', float(fine.std()))
    a = s.at(2, (X, Yy, 2048, 2048))
    p = [small(show(v, J.EV)[a.cut], 700) for v in arms(a)]
    sh = np.clip(.5 + .5 * (np.gradient(fine, 8.0)[0] + np.gradient(fine, 8.0)[1]) * 2, 0, 1)
    p.append(np.repeat(cv2.resize(sh.astype(np.float32), (700, 700))[..., None], 3, 2))
    save(f'{OUT}/true.jpg', np.vstack([row(p[:3]), row(p[3:])]))
    for cx, cy in ((X + 500, Yy + 500), (X + 1200, Yy + 1100)):
        a = s.at(1, (cx, cy, 400, 400))
        save(f'{OUT}/true-crop-{cx}-{cy}.png', row([show(v, J.EV)[a.cut] for v in arms(a)]))
        print('crop', cx, cy)
    import json
    gy, gx = np.gradient(fine, 8.0)
    q = slice(20, -20)
    tilt = np.degrees(np.arctan(np.hypot(gx, gy)))[q, q]
    out = dict(rectangle_upright=[X, Yy, 2048, 2048], measured_tilt_degrees_median=float(np.median(tilt)), measured_tilt_degrees_p90=float(np.percentile(tilt, 90)),
               fine_height_sd_master_px=float(fine[q, q].std()))
    json.dump(out, open('trueshell.json', 'w'), indent=1)
    print(out)
