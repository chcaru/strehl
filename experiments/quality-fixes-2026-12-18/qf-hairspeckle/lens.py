"""How much of the hairs' fine colour could the lens draw from hairs of slowly varying colour?

    python lens.py MASTER DEPTH.json WARPMAP CAPTURE x,y,n,plane [...]

The mean of three planes, as measured. Red (and blue) is predicted from green through the best 7 x 7 kernel (it takes in
any lateral shift, any difference of blur or focus between colours) times the place's own slow colour (sigma 8 px). What
the prediction leaves is colour that changes along or between hairs. Control: the same fit on a hair picture made of
green alone, red and blue being green blurred and shifted, with the model's noise: there the lens must explain it all.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

from detect import hair, white
from planes import INV, corr, fine, planes, rms
from rawplane import A7CR, WB, Stack


def predict(v, r=3):
    out = v.copy()
    lp = np.stack([ndi.gaussian_filter(v[..., c], 8) for c in range(3)], -1)
    for c in (0, 2):
        tint = lp[..., c] / lp[..., 1]
        cols = [(np.roll(v[..., 1] - lp[..., 1], (dy, dx), (0, 1)) * tint) for dy in range(-r, r + 1) for dx in range(-r, r + 1)]
        A = np.stack([k[8:-8, 8:-8].ravel() for k in cols], 1).astype(np.float64)
        h = np.linalg.lstsq(A, (v[..., c] - lp[..., c])[8:-8, 8:-8].ravel(), rcond=None)[0]
        out[..., c] = lp[..., c] + sum(k * a for k, a in zip(cols, h))
    return out


if __name__ == '__main__':
    im, w = tifffile.memmap(sys.argv[1], mode='r'), white(sys.argv[1])
    s = Stack(sys.argv[4], sys.argv[2], sys.argv[3], im)
    rng = np.random.default_rng(0)
    for a in sys.argv[5:]:
        x, y, n, p0 = (int(v) for v in a.split(','))
        m = hair(np.nan_to_num(np.asarray(im[y:y + n, x:x + n, :3], np.float32)) / w)
        m[:12] = m[-12:] = m[:, :12] = m[:, -12:] = False
        v = np.mean(planes(s, x, y, n, [p0, p0 + 1, p0 + 2])[0], 0)
        lp = np.stack([ndi.gaussian_filter(v[..., c], 8) for c in range(3)], -1)
        plant = v.copy()
        for c, sig, sh in ((0, .7, (.3, -.3)), (2, .3, (-.2, .1))):
            plant[..., c] = lp[..., c] / lp[..., 1] * ndi.shift(ndi.gaussian_filter(v[..., 1], sig), sh, order=3, mode='nearest')
        dn = np.maximum(plant, 0) * 14848 / np.array(WB)
        plant = plant + rng.normal(size=v.shape) * np.sqrt((.4040 * dn + 1.334 ** 2) / np.array([3, 6, 3])) / 14848 * np.array(WB)
        for name, u in (('measured', v), ('control', plant)):
            f, p = fine(u @ INV / w), fine(predict(u) @ INV / w)
            print('%-18s %-9s fine colour rms %.2f; the lens model %.2f, agreeing %.3f; share left over %.2f' % (
                a, name, rms(f, m), rms(p, m), corr(f, p, m), (rms(f - p, m) / rms(f, m)) ** 2))
