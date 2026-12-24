"""python five.py : the inputs of the mix mended 2, in m/floor5 and m/crossed5 (links to the old files, but for the outline and the cleaned light).
1 The cover over the crumb at the seam (upright 3261, 4215) is made again, from 90 px straight above in each capture, moved by the seam's own lean, so slot and beads run on. DRAWN.
2 The bites the outline cut into skin that both captures hold are filled by hand polygons.
3 Along the two rims the outline follows the edge of the skin in the crossed capture (its rim throws no haze): row by row where the red light falls to a third between skin and ground,
  a median over 41 rows, then smooth; grains and hairs standing out from that edge stay by their own light. mask: look/z/five-alpha.png"""
import cv2, os, numpy as np
from clean_heal import eased
from grade import ss, disc
from reg import warp
from where import W
DN = 14848; G = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
BITES = [[(4557, 2425), (4558, 2441), (4575, 2446), (4590, 2440), (4590, 2417), (4572, 2414), (4558, 2424)]]
CRUMB = (3261, 4215, 20, 38); FROM = -90
RIMS = (('left', -1, 5450, 6700), ('right', 1, 5518, 6420))
if __name__ == '__main__':
    for n, src in (('floor', 'clean2.npy'), ('crossed', 'specks2.npy')):
        os.makedirs(W + 'm/%s5' % n, exist_ok=True)
        for f in os.listdir(W + 'm/' + n):
            t = W + 'm/%s5/%s' % (n, f)
            if f not in ('alpha.npy', src) and not os.path.exists(t): os.link(W + 'm/%s/%s' % (n, f), t)
        m = np.load(W + 'm/%s/%s' % (n, src)); eased(m, CRUMB, FROM); np.save(W + 'm/%s5/%s' % (n, src), m); del m
    B = warp(np.load(W + 'm/crossed/up.npy')); al = np.load(W + 'm/floor/alpha.npy'); cr = np.load(W + 'm/crossed/alpha.npy'); new = al.astype(np.float32) / 255; use = np.zeros_like(new)
    for side, s, y0, y1 in RIMS:
        ys = np.arange(y0, y1); a, b = (1700, 3000) if s < 0 else (3400, 4500); X = np.array([np.flatnonzero(al[y, a:b] > 127)[0 if s < 0 else -1] + a for y in ys], float); k = np.ones(len(X), bool)
        for _ in range(6): c = np.polyfit(ys[k] - y0, X[k], 5); k = np.abs(X - np.polyval(c, ys - y0)) < 8
        x0 = np.polyval(c, ys - y0); u = np.arange(-60, 61); r = cv2.remap(B[y0 - 50:y1 + 50, :, 0] * DN, (x0[:, None] + s * u).astype(np.float32), np.repeat(ys[:, None] - y0 + 50, 121, 1).astype(np.float32), cv2.INTER_LINEAR)
        r = np.stack([np.median(r[max(i - 20, 0):i + 21], 0) for i in range(len(ys))]); lo = np.median(r[:, 105:], 1); hi = np.minimum(np.median(r[:, 25:43], 1), 18); over = G(r, .8) > (lo + .35 * (hi - lo))[:, None]
        e = np.array([np.flatnonzero(o[:85])[-1] - 60 for o in over], float); e = np.array([np.median(e[max(i - 20, 0):i + 21]) for i in range(len(e))]); e = np.convolve(np.pad(e, 30, 'edge'), np.exp(-.5 * (np.arange(-30, 31) / 10) ** 2) / np.exp(-.5 * (np.arange(-30, 31) / 10) ** 2).sum(), 'valid')
        print(side, 'edge against the old plain curve, px', e[::120].round(1)); edge = x0 + s * (e + 1)
        xs = np.arange(new.shape[1], dtype=np.float32); d = s * (xs[None] - edge[:, None].astype(np.float32)); skin = np.clip(.5 - d / 1.6, 0, 1)      # 1 inside the skin, soft over 1.6 px
        c = G(B[y0:y1].max(-1) * DN, .8); c8 = np.clip(c, 0, 60).astype(np.float32); top = c8 - cv2.medianBlur((c8 * 4).astype(np.uint8), 31) / 4.; grain = ss(G(cv2.dilate((top > 6).astype(np.uint8), disc(1)), .8), .2, .8) * (d < 20)
        t = np.maximum(skin, grain); w = np.clip(np.minimum(ys - y0, y1 - 1 - ys) / 12, 0, 1)[:, None] * (np.abs(d) < 60); new[y0:y1] = new[y0:y1] * (1 - w) + t * w; use[y0:y1] = np.maximum(use[y0:y1], w)
    n_, lab, st, _ = cv2.connectedComponentsWithStats((new > .3).astype(np.uint8)); k = st[:, 4] < 120; k[0] = False; new = np.where(k[lab] & (use > 0) & (al < 128), 0, new)      # single hits
    for p in BITES:
        z = np.zeros_like(al); cv2.fillPoly(z, [np.array(p, np.int32)], 1); z = G(z, .8); new = np.maximum(new, z); use = np.maximum(use, z)
    np.save(W + 'm/floor5/alpha.npy', (new * 255 + .5).astype(np.uint8)); np.save(W + 'm/crossed5/alpha.npy', (np.where(use > 0, np.maximum(cr / 255. * (1 - use), new * use) + 0, cr / 255.) * 255 + .5).astype(np.uint8))
    d = new - al / 255.; print('outline changed over .5 at %d px: %d taken off, %d given back' % ((np.abs(d) > .5).sum(), (d < -.5).sum(), (d > .5).sum())); np.save(W + 'look/z/use.npy', (use * 255).astype(np.uint8))
