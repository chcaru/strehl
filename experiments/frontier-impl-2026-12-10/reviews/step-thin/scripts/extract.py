"""Lane step-thin: the measurement extracts of one render (called by render.py).

  python -I extract.py <render out dir> <y0,x0,h,w[;y0,x0,h,w...]>

- roi<i>.npy: the linear master's RGB (BT.709 linear, pre-tone) inside ROI i, float16;
- web.npy: the whole linear master resized to the owner's Web preset long edge (2546 px), Mitchell-Netravali
  B = C = 1/3 in linear light, float16 (the display transform and the preset's output sharpening are applied
  later, the same for every arm);
- result-roi<i>.png: the product's own display rendering (result.tiff, 16-bit sRGB) inside ROI i, 8 bit;
- extract.json: shapes, ROI, the scale of the Web image.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

WEB = 2546


def mitchell(x):
    x = np.abs(x)
    B = C = 1.0 / 3.0
    return np.where(x < 1, ((12 - 9 * B - 6 * C) * x ** 3 + (-18 + 12 * B + 6 * C) * x ** 2 + (6 - 2 * B)) / 6,
                    np.where(x < 2, ((-B - 6 * C) * x ** 3 + (6 * B + 30 * C) * x ** 2 + (-12 * B - 48 * C) * x
                                     + (8 * B + 24 * C)) / 6, 0.0))


def resize_axis(a, n_out, axis):
    n_in = a.shape[axis]
    scale = n_in / n_out
    support = 2.0 * scale
    centres = (np.arange(n_out) + 0.5) * scale - 0.5
    k = int(np.ceil(support)) * 2 + 1
    left = np.floor(centres - support).astype(int) + 1
    idx = left[:, None] + np.arange(k)[None, :]
    w = mitchell((idx - centres[:, None]) / scale)
    w /= w.sum(1, keepdims=True)
    idx = np.clip(idx, 0, n_in - 1)
    a = np.moveaxis(a, axis, 0)
    out = np.zeros((n_out,) + a.shape[1:], np.float32)
    for j in range(k):
        out += w[:, j].reshape((-1,) + (1,) * (a.ndim - 1)).astype(np.float32) * a[idx[:, j]]
    return np.moveaxis(out, 0, axis)


def main(d, roi):
    d = pathlib.Path(d)
    rois = [[int(v) for v in r.split(',')] for r in roi.split(';')]
    m = tifffile.imread(str(d / 'master.tiff'))[..., :3]
    H, W = m.shape[:2]
    for i, (y0, x0, h, w) in enumerate(rois):
        np.save(d / ('roi%d.npy' % i), m[y0:y0 + h, x0:x0 + w].astype(np.float16))
    nh = int(round(H * WEB / W))
    small = resize_axis(resize_axis(m.astype(np.float32), WEB, 1), nh, 0)
    np.save(d / 'web.npy', small.astype(np.float16))
    del m, small
    r = d / 'result.tiff'
    if r.exists():
        a = tifffile.imread(str(r))[..., :3]
        for i, (y0, x0, h, w) in enumerate(rois):
            c = a[y0:y0 + h, x0:x0 + w]
            Image.fromarray((c.astype(np.float64) / 65535 * 255 + 0.5).astype(np.uint8)).save(d / ('result-roi%d.png' % i))
    (d / 'extract.json').write_text(json.dumps(dict(rois=rois, master_shape=[H, W], web_shape=[nh, WEB],
                                                    web_scale=WEB / W)) + '\n')
    print('extract', d.name, 'rois', rois, 'web', (nh, WEB))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
