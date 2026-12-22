"""python arms.py BASE.tiff DEPTH.json WARPMAP CAPTURE x,y,n,plane [...] -- ARM.tiff [ARM.tiff ...]
Every arm on the same places and the same hair pixels (the base's). Per arm, over all places: fine and lone per 1000
(detect.py), pixels 2 or more from their 3 x 3 median per 1000, rms of the fine colour, and how it stands to the mean of
three planes decoded without the engine (planes.py, with the 1 px colour smoothing): arm = gain x planes + rest.
An arm `NAME-onlyP` is plane P alone, which the engine frames differently: it is brought to the base's pixels by one cubic
interpolation (its own cover from its render log, then a shift fitted on green)."""
import pathlib
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi, optimize

from detect import detect, hair, white
from planes import INV, fine, planes, smooth
from rawplane import A7CR, Stack

def one_plane(a, k1, s, p, x, y, n, base):
    px, py = s.where(p, np.arange(x, x + n), np.arange(y, y + n))
    X, Y = 4752 + (px - 4752) / k1, 3168 + (py - 3168) / k1
    x0, y0 = int(X[0]) - 12, int(Y[0]) - 12
    c = np.nan_to_num(np.asarray(a[y0:y0 + n + 26, x0:x0 + n + 26, :3], np.float32))
    band = lambda v: (lambda u: u - ndi.gaussian_filter(u, 8))(ndi.gaussian_filter(v, 1))
    t = band(np.nan_to_num(np.asarray(base[y:y + n, x:x + n, 1], np.float32)))

    def at(k, d):
        yy, xx = np.meshgrid(Y - y0 + d[1], X - x0 + d[0], indexing='ij')
        return ndi.map_coordinates(c[..., k], [yy, xx], order=3, mode='nearest')

    def loss(d):
        v = band(at(1, d))
        return 1 - (v * t).sum() / np.sqrt((v * v).sum() * (t * t).sum())
    b = min((loss((i, j)), i, j) for i in range(-8, 9) for j in range(-8, 9))
    r = optimize.minimize(loss, b[1:], method='Nelder-Mead', options=dict(
        xatol=.01, fatol=1e-6, initial_simplex=[b[1:], (b[1] + .3, b[2]), (b[1], b[2] + .3)]))
    return np.stack([at(k, r.x) for k in range(3)], -1), (r.x[0], r.x[1], 1 - r.fun)


if __name__ == '__main__':
    i = sys.argv.index('--')
    at, arms = [tuple(int(v) for v in a.split(',')) for a in sys.argv[5:i]], sys.argv[i + 1:]
    im, w = tifffile.memmap(sys.argv[1], mode='r'), white(sys.argv[1])
    s = Stack(sys.argv[4], sys.argv[2], sys.argv[3], im)
    ref = []
    for x, y, n, p in at:
        t = np.nan_to_num(np.asarray(im[y:y + n, x:x + n, :3], np.float32))
        cam, tc = np.mean(planes(s, x, y, n, [p, p + 1, p + 2])[0], 0), t @ A7CR.T.astype(np.float32)
        g = np.array([(cam[..., c] * tc[..., c]).sum() / (cam[..., c] ** 2).sum() for c in range(3)], np.float32)
        m = hair(t / w)
        m[:12] = m[-12:] = m[:, :12] = m[:, -12:] = False
        ref.append((m, fine(smooth(cam) * g @ INV / w)))
    print('hair px', [int(m.sum()) for m, _ in ref])
    for f in arms:
        a = tifffile.memmap(f, mode='r')
        S = np.zeros(8)
        only = re.search(r'only(\d+)$', pathlib.Path(f).parent.name)
        if only:
            k1 = float(re.search(r'field of view scaled to ([\d.]+)', (pathlib.Path(f).parent / 'render.log').read_text('utf-8', 'replace'))[1])
        for (x, y, n, _), (m, r) in zip(at, ref):
            if only:
                v, sh = one_plane(a, k1, s, int(only[1]), x, y, n, im)
                print('   ', pathlib.Path(f).parent.name, (x, y), 'shift fitted (%.2f, %.2f) px, green agrees %.3f' % sh)
                v = v / w
            else:
                v = np.nan_to_num(np.asarray(a[y:y + n, x:x + n, :3], np.float32)) / w
            d, k, l = detect(v)
            q = fine(v)
            S += [m.sum(), (k & m).sum(), (l & m).sum(), ((d >= 2) & m).sum(), (q[m] ** 2).sum(), (r[m] ** 2).sum(),
                  (q[m] * r[m]).sum(), 0]
        n, k, l, j, qq, rr, qr, _ = S
        g = qr / rr
        print('%-20s over 4: %5.2f, lone %5.2f, over 2: %6.2f per 1000; fine colour rms %.3f; to the planes: gain %.2f, '
              'agreeing %.3f, rest rms %.3f' % (pathlib.Path(f).parent.name, 1000 * k / n, 1000 * l / n, 1000 * j / n,
                                                np.sqrt(qq / n), g, qr / np.sqrt(qq * rr), np.sqrt(max(qq - qr * qr / rr, 0) / n)))
