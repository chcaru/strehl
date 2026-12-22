"""Are the dots in the open ground fixed sensor sites (short straight lines, all one way in one place) or strikes (anywhere)?

    python dotlines.py <crops folder> <name=run folder>[=register json] [...]

Dots: local peaks of light less its blur of 4 px, over a fixed 150e-6, in open ground over 60 px from the animal (groundlook.py's
mask). In tiles of 640 px the direction is the one in which most dots have two or more others within 60 px along it and 1.5 px across
it. Given: the share of dots with that in the best direction, and the median over the other directions, which is chance.
Controls: the same dots scattered at random in the open ground of their tile (best of all directions again: the null of strikes), and
that scatter with a third of the dots replaced by lines of five, 12 px apart, which must be found.
Also writes the pair of the band beside the animal that is crushed to about zero light, light x1267 on both sides.
"""
import json
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

import keyholes as K

GAIN, T, LEVEL = 0.18 / 0.000142, 640, 150e-6
rng = np.random.default_rng(0)
ANG = np.deg2rad(np.arange(0, 180, 5))


def shares(p):
    d = p[None] - p[:, None]
    near = (np.hypot(d[..., 0], d[..., 1]) < 60) & (np.hypot(d[..., 0], d[..., 1]) > 2)
    return np.array([((near & (np.abs(d[..., 0] * np.sin(t) - d[..., 1] * np.cos(t)) < 1.5)).sum(1) >= 2).mean() for t in ANG])


def main(out, runs):
    base, sheets = None, []
    for name, folder, reg in runs:
        A = np.array(json.load(open(reg))['affine'], float) if reg else np.eye(2, 3)
        im = tifffile.memmap(folder + '/master.tiff')
        y = np.asarray(im) @ K.LUM
        if base is None:
            g = K.ground(y, .000142, [(9000, 5000), (9000, 600), (2500, 150), (100, 300), (6300, 150)])
            base = cv2.distanceTransform(g.astype(np.uint8), cv2.DIST_L2, 5)
        mask = cv2.warpAffine(base, A, (y.shape[1], y.shape[0]), flags=cv2.INTER_NEAREST) > 60
        d = y - cv2.GaussianBlur(y, (0, 0), 4)
        pk = (d == cv2.dilate(d, np.ones((5, 5), np.uint8))) & (d > LEVEL) & mask
        rows = []
        for v in range(0, y.shape[0] - T + 1, T):
            for u in range(0, y.shape[1] - T + 1, T):
                M = mask[v:v + T, u:u + T]
                b, a = np.nonzero(pk[v:v + T, u:u + T])
                if M.mean() < .3 or not 20 <= len(a) <= 6000:
                    continue
                p = np.stack([a, b], 1).astype(np.float32)
                s = shares(p)
                fb, fa = np.nonzero(M)
                k = rng.choice(len(fa), len(a), replace=False)
                q = np.stack([fa[k], fb[k]], 1).astype(np.float32)
                n = shares(q)
                w = q.copy()
                L = len(w) // 15
                for i in range(L):
                    w[5 * i:5 * i + 5] = w[5 * i] + np.arange(5)[:, None] * 12 * np.array([np.cos(.5), np.sin(.5)])
                c = shares(w.astype(np.float32))
                rows.append((u, v, len(a), M.sum(), s.max(), np.median(s), np.rad2deg(ANG[s.argmax()]), n.max(), np.median(n), c.max(), np.median(c)))
        r = np.array(rows)
        w = r[:, 2] / r[:, 2].sum()
        ex = lambda i, j: float((w * (r[:, i] - r[:, j]) / np.maximum(1 - r[:, j], .05)).sum())
        print('== %s: %d dots in %d tiles, %.0f a megapixel' % (name, r[:, 2].sum(), len(r), r[:, 2].sum() / r[:, 3].sum() * 1e6))
        print('  on a line, best direction %.1f %%, other directions %.1f %%, over chance %.1f %%' % (100 * (w * r[:, 4]).sum(), 100 * (w * r[:, 5]).sum(), 100 * ex(4, 5)))
        print('  scattered at random:       %.1f %%, %.1f %%, %.1f %%;  with a third planted in lines: %.1f %%, %.1f %%, %.1f %%' % tuple(
            100 * t for t in ((w * r[:, 7]).sum(), (w * r[:, 8]).sum(), ex(7, 8), (w * r[:, 9]).sum(), (w * r[:, 10]).sum(), ex(9, 10))))
        for t in r[r[:, 2].argsort()[::-1][:10]]:
            c = np.rad2deg(np.arctan2(t[1] + T / 2 - y.shape[0] / 2, t[0] + T / 2 - y.shape[1] / 2)) % 180
            print('    tile (%4d, %4d): %4d dots, best direction %3.0f degrees (away from the middle of the frame: %3.0f), %.0f %% against %.0f %%' % (t[0], t[1], t[2], t[6], c, 100 * t[4], 100 * t[5]))
        u, v = np.round(A @ [8850, 3700, 1]).astype(int)
        sheets.append((name, np.array(im[v:v + 400, u:u + 400])))
        t = 1e6 * (sheets[-1][1] @ K.LUM)
        print('  band beside the animal, 400 px at (%d, %d): light x1e6 5/50/95 %% %.1f %.1f %.1f, at or under zero %.1f %%' % (u, v, *np.percentile(t, (5, 50, 95)), 100 * (t <= 0).mean()))
    s = Image.new('RGB', (len(runs) * 406 - 6, 422), (40, 40, 40))
    for i, (n, c) in enumerate(sheets):
        c = np.clip(c * GAIN, 0, 1)
        s.paste(Image.fromarray((np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)), (406 * i, 22))
        ImageDraw.Draw(s).text((406 * i + 4, 3), n + ', light x%d' % GAIN, (230, 230, 230), font=ImageFont.load_default(13))
    s.save(out + '/ground-crushed-band_master_x8850_y3700_400x1.png')


if __name__ == '__main__':
    main(sys.argv[1], [(a.split('=') + [''])[:3] for a in sys.argv[2:]])
