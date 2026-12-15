"""Review crops: the weevil as it was | as a first stack, developed with the photograph's saved edits (SDR sRGB, the
one display transform), native and 2x by pixel repetition, and at Web size from the preset's emulation.

  python -I crops.py <masters dir> <developed dir> <res dir> <pictures dir>

Places, chosen on the as-it-was arm (not the arm under test): 'texture' = the 384 px subject window with the most
0.06-0.15 cycles/px green power over its level squared (mid-band texture, neutral to the fine bands the arms differ
in); 'edge' = the 192 px window holding the most strong-edge pixels (top 0.5 % Sobel) with a glint (a sample over
the 99.9th percentile) in it. Origins in master pixels written to <pictures>/crops.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def bp(t, lo, hi):
    n = t.shape[0]
    f = np.fft.fftfreq(n)
    fr = np.hypot(f[:, None], f[None, :])
    w = np.outer(np.hanning(n), np.hanning(n))
    F = np.fft.fft2(w * (t - t.mean()))
    return float(np.sum(np.abs(F[(fr >= lo) & (fr < hi)]) ** 2))


def pair(imgs, y, x, s, z):
    ps = []
    for im in imgs:
        c = im[y:y + s, x:x + s]
        if z > 1:
            c = c.repeat(z, 0).repeat(z, 1)
        ps.append(c)
    gap = np.zeros((ps[0].shape[0], 4, 3), np.uint8)
    return np.concatenate([ps[0], gap, ps[1]], 1)


def main(mdir, ddir, rdir, pdir):
    pdir = pathlib.Path(pdir)
    pdir.mkdir(parents=True, exist_ok=True)
    A = tifffile.imread('%s/asis/master.tiff' % mdir)[..., :3].astype(np.float32)
    La = A @ LUMA
    H, W = La.shape
    top = np.percentile(La[::8, ::8], 99.9)
    best, bv = None, -1
    for y in range(0, H - 384, 128):
        for x in range(0, W - 384, 128):
            if (La[y:y + 384:4, x:x + 384:4] > 0.1 * top).mean() < 0.8:
                continue
            v = bp(A[y:y + 384, x:x + 384, 1], .06, .15) / max(La[y:y + 384, x:x + 384].mean(), 1e-6) ** 2
            if v > bv:
                best, bv = (y, x), v
    gy = np.zeros_like(La)
    gx = np.zeros_like(La)
    gy[1:-1] = La[2:] - La[:-2]
    gx[:, 1:-1] = La[:, 2:] - La[:, :-2]
    gm = np.hypot(gy, gx)
    strong = gm >= np.percentile(gm[La > 0.1 * top], 99.5)
    glint = La > top
    eb, ev = None, -1
    for y in range(0, H - 192, 96):
        for x in range(0, W - 192, 96):
            if not glint[y:y + 192, x:x + 192].any():
                continue
            v = strong[y:y + 192, x:x + 192].sum()
            if v > ev:
                eb, ev = (y, x), v
    del A, La, gm, gy, gx
    dev = [(tifffile.imread('%s/%s-dev.tiff' % (ddir, a))[..., :3].astype(np.float32) / 65535 * 255 + 0.5).astype(np.uint8)
           for a in ('asis', 'first')]
    rec = {}
    y, x = best
    Image.fromarray(pair(dev, y, x, 384, 1)).save(pdir / '1-weevil-texture-native.png')
    rec['1-weevil-texture-native'] = dict(origin_master_yx=[int(y), int(x)], size=384, zoom=1)
    Image.fromarray(pair(dev, y + 96, x + 96, 192, 2)).save(pdir / '2-weevil-texture-2x.png')
    rec['2-weevil-texture-2x'] = dict(origin_master_yx=[int(y + 96), int(x + 96)], size=192, zoom=2)
    y, x = eb
    Image.fromarray(pair(dev, y, x, 192, 2)).save(pdir / '3-weevil-edge-glint-2x.png')
    rec['3-weevil-edge-glint-2x'] = dict(origin_master_yx=[int(y), int(x)], size=192, zoom=2)
    webs = [np.load('%s/web-%s.npy' % (rdir, a)) for a in ('asis', 'first')]
    f = 2546 / W
    cy, cx = int((best[0] + 192) * f), int((best[1] + 192) * f)
    wy, wx = max(0, cy - 192), max(0, cx - 192)
    Image.fromarray(pair(webs, wy, wx, 384, 1)).save(pdir / '4-weevil-web.png')
    rec['4-weevil-web'] = dict(origin_web_yx=[wy, wx], size=384, zoom=1, web_scale=f)
    (pdir / 'crops.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(rec)


if __name__ == '__main__':
    main(*sys.argv[1:5])
