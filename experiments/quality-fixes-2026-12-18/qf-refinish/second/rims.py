"""The two rims of the wing cases, evened (mend 5). python rims.py, after matte.py: alpha.npy again; the old one is kept as alpha-matte.npy.

matte.py takes from every px of the ground 2 % of the brightest light near by, as glow. Beside the bright line that runs along the rim this is more
light than the dark skin outside the line has, so the skin went, px by px, wherever the line happened to be bright: a torn edge. On the other side the
glow that is left over stayed, in lumps. Here the edge is read from the skin's own red light in this same master, row by row: a running median over 41
rows takes the specks and the noise out, and the edge lies where the red has fallen to a third of the way from skin to ground. Then it is smoothed.
Grains and hairs that stand out from the edge stay by their own light, as before. Rows: hand-set, where the wing case stands before open ground."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
import os, shutil, json, cv2, numpy as np
from grade import ss, disc
from where import D
cv2.setNumThreads(4); DN = 14848.; G = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
RIMS = (('left', -1, 5450, 6700), ('right', 1, 5518, 6420)); SKIN, SHARE, SOFT = 18., .35, 3.       # DN of dark skin at most; share of the fall; px


def edges(al, m, y0, y1, s):
    """-> rows, plain curve through the old outline, the edge as px outside that curve"""
    ys = np.arange(y0, y1); a, b = (1700, 3000) if s < 0 else (3400, 4500); X = np.array([np.flatnonzero(al[y, a:b] > 127)[0 if s < 0 else -1] + a for y in ys], float); k = np.ones(len(X), bool)
    for _ in range(6): c = np.polyfit(ys[k] - y0, X[k], 5); k = np.abs(X - np.polyval(c, ys - y0)) < 8
    x0 = np.polyval(c, ys - y0); u = np.arange(-60, 61); red = np.asarray(m[y0 - 50:y1 + 50, :, 0]).astype(np.float32) * DN
    r = cv2.remap(red, (x0[:, None] + s * u).astype(np.float32), np.repeat(ys[:, None] - y0 + 50, 121, 1).astype(np.float32), cv2.INTER_LINEAR)
    r = np.stack([np.median(r[max(i - 20, 0):i + 21], 0) for i in range(len(ys))]); lo = np.median(r[:, 105:], 1); hi = np.minimum(np.median(r[:, 25:43], 1), SKIN); over = G(r, .8) > (lo + SHARE * (hi - lo))[:, None]
    e = np.array([np.flatnonzero(o[:85])[-1] - 60 for o in over], float); e = np.array([np.median(e[max(i - 20, 0):i + 21]) for i in range(len(e))]); w = np.exp(-.5 * (np.arange(-30, 31) / 10) ** 2)
    return ys, x0, np.convolve(np.pad(e, 30, 'edge'), w / w.sum(), 'valid'), s * (X - x0)


def main():
    if not os.path.exists(D + 'alpha-matte.npy'): shutil.copyfile(D + 'alpha.npy', D + 'alpha-matte.npy')
    al = np.load(D + 'alpha-matte.npy'); m = np.load(D + 'up.npy', mmap_mode='r'); new = al.astype(np.float32) / 255; out = {}
    for side, s, y0, y1 in RIMS:
        ys, x0, e, old = edges(al, m, y0, y1, s); edge = x0 + s * (e + 1); xs = np.arange(new.shape[1], dtype=np.float32); d = s * (xs[None] - edge[:, None].astype(np.float32)); skin = ss(-d, -SOFT / 2, SOFT / 2)
        c = np.clip(G(np.asarray(m[y0:y1]).max(-1) * DN, .8), 0, 60); top = c - cv2.medianBlur((c * 4).astype(np.uint8), 31) / 4.; grain = ss(G(cv2.dilate((top > 6).astype(np.uint8), disc(1)), .8), .2, .8) * ((d < 20) | (al[y0:y1] > 127))
        t = np.maximum(skin, grain); w = np.clip(np.minimum(ys - y0, y1 - 1 - ys) / 12, 0, 1)[:, None] * (np.abs(d) < 60); new[y0:y1] = new[y0:y1] * (1 - w) + t * w; out[side] = dict(rows=[y0, y1], curve=x0.round(1).tolist(), edge=e.round(1).tolist(), old=old.round(1).tolist())
        print(side, 'edge outside the old plain curve, px', e[::120].round(1))
    n, lab, st, _ = cv2.connectedComponentsWithStats((new > .3).astype(np.uint8)); k = st[:, 4] < 120; k[0] = False; new = np.where(k[lab] & (al < 128), 0, new)      # single hits
    np.save(D + 'alpha.npy', (new * 255 + .5).astype(np.uint8)); json.dump(out, open(D + 'rims.json', 'w')); d = new - al / 255.
    print('outline changed over half at %d px: %d taken off, %d given back' % ((np.abs(d) > .5).sum(), (d < -.5).sum(), (d > .5).sum()))


if __name__ == '__main__': main()
