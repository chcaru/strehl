"""The rubric as numbers, on finished upright plates, with inputs that must fail each line.

    python rubric.py OUT.json NAME=PLATE.tif ...

Works at 1/8 size on codes of 255. The animal: everything over 6 codes after a small median, closed over 40 px, the largest piece and what lies within 1 % of the long edge of it.
Lines: ground (share of the rest at exact black), whole (share of the frame's border the animal touches), upright (degrees between its long axis and the vertical), centred (offset of its box,
share of the frame), bright (median code), dark share (under 10 codes), all round (darkest over brightest of 8 sectors of the outer third, medians), strays (pieces apart from the animal), glints (points over
the local median by 4 times and over 180, per 1,000 cells), blown (share at 254 or more in any colour)."""
import json
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as nd


def small(p):
    m = tifffile.memmap(p) if tifffile.TiffFile(p).pages[0].compression == 1 and tifffile.TiffFile(p).pages[0].is_memmappable else tifffile.imread(p)
    s = 255 / np.iinfo(m.dtype).max
    h, w = m.shape[0] // 8, m.shape[1] // 8
    a, z, x = np.empty((h, w, 3), np.float32), np.empty((h, w), np.float32), np.empty((h, w), np.float32)
    for i in range(0, h, 64):
        b = np.array(m[i * 8:(i + 64) * 8, :w * 8, :3]).astype(np.float32) * s
        b = b[:b.shape[0] // 8 * 8].reshape(-1, 8, w, 8, 3)
        a[i:i + 64], z[i:i + 64], x[i:i + 64] = b.mean((1, 3)), (b.max(-1) == 0).mean((1, 3)), b.max((1, 3, 4))
    return a, z, x


def animal(y):
    b = nd.binary_closing(np.pad(nd.median_filter(y, 5) > 6, 12), np.ones((11, 11)))[12:-12, 12:-12]
    lab, n = nd.label(b)
    big = lab == 1 + np.argmax(nd.sum(b, lab, range(1, n + 1)))
    return nd.binary_fill_holes(big), lab, n


def rubric(a, z, x):
    y = a @ np.array([.2126, .7152, .0722], np.float32)
    q, lab, n = animal(y)
    h, w = y.shape
    near = nd.binary_dilation(q, iterations=max(h, w) // 100)
    v, u = np.nonzero(q)
    c = np.cov(np.stack([u, v]))
    e, V = np.linalg.eigh(c)
    ang = np.degrees(np.arctan2(V[0, 1], V[1, 1]))
    ang = (ang + 90) % 180 - 90
    d = nd.distance_transform_edt(np.pad(q, 1))[1:-1, 1:-1]
    ring = q & (d < np.percentile(d[q], 40)) & (d > 2)
    yy, xx = np.mgrid[:h, :w]
    sec = ((np.degrees(np.arctan2(yy - v.mean(), xx - u.mean())) + 180) // 45).astype(int) % 8
    med = np.array([np.median(y[ring & (sec == k)]) if (ring & (sec == k)).sum() > 20 else np.nan for k in range(8)])
    stray = 0
    dots, k = nd.label((nd.maximum_filter(x, 3) > 25) & ~near)
    border = np.r_[q[1], q[-2], q[:, 1], q[:, -2]]
    loc = nd.median_filter(y, 15)
    pk = (x == nd.maximum_filter(x, 5)) & (x > 180) & (x > 4 * loc) & q
    return dict(ground=float(z[~near].mean()), touches_border=float(border.mean()), upright_deg=float(ang), off_centre=float(max(abs((u.min() + u.max()) / 2 / w - .5), abs((v.min() + v.max()) / 2 / h - .5))),
                fill=float(max(np.ptp(u) / w, np.ptp(v) / h)), median_code=float(np.median(y[q])), dark_share=float((y[q] < 10).mean()), all_round=float(np.nanmin(med) / np.nanmax(med)), strays=int(k), glints_per_1000=float(1000 * pk.sum() / q.sum()), blown=float((x[q] >= 254).mean()))


def spoil(a, z, x):
    h, w = z.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), 12, 1)
    r = lambda t: cv2.warpAffine(t, M, (w, h))      # noqa: E731
    yield 'turned 12 degrees', r(a), 1 - r(1 - z), r(x)
    s = int(.25 * h)
    sh = lambda t: np.concatenate([t[s:], np.zeros_like(t[:s]) + (1 if t is z else 0)])      # noqa: E731
    yield 'cut by the frame', sh(a), sh(z), sh(x)
    g = np.linspace(.12, 1, w)[None, :].astype(np.float32)
    yield 'lit from one side', a * g[..., None], z, x * g
    yield 'three stops darker', a * .42, z, x * .42
    rng = np.random.default_rng(3)
    b, c, t = a.copy(), z.copy(), x.copy()
    for _ in range(40):
        i, j = rng.integers(4, h - 4), rng.integers(4, w - 4)
        b[i, j] += 40; c[i, j] = 0; t[i, j] += 120
    yield '40 dust dots', b, c, t
    yield 'ground at 2 codes', a + 2, z * 0, x + 2
    yield 'glints cut at 150', np.minimum(a, 150), z, np.minimum(x, 150)
    yield 'blown', np.minimum(a * 2.2, 255), z, np.minimum(x * 2.2, 255)


if __name__ == '__main__':
    out = {}
    keys = None
    for k, arg in enumerate(sys.argv[2:]):
        name, p = arg.split('=')
        t = small(p)
        out[name] = rubric(*t)
        keys = keys or list(out[name])
        if k == 0:
            print('%-28s' % '', *('%9s' % q[:9] for q in keys))
        print('%-28s' % name, *('%9.3f' % out[name][q] for q in keys))
        if k == 0:
            for n, *u in spoil(*t):
                out[name + ' / ' + n] = v = rubric(*u)
                print('  %-26s' % n, *('%9.3f' % v[q] for q in keys))
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
