"""Quick look at one archived RAW: restore, decode, print level statistics, write a small sRGB-ish PNG.

  python look.py <capture folder> <frame name, e.g. frame-000001.ARW> <out.png> [--crop X Y W H] [--gain G]

Half-resolution RGB from the CFA quads (R, mean G, B), black 512 removed, as-shot-free fixed white balance
(R x2.2, B x1.6: display only), gain to put the 99.5th percentile of green at 0.9 unless --gain, sRGB curve.
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure as M  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('name')
    ap.add_argument('out')
    ap.add_argument('--crop', type=int, nargs=4)
    ap.add_argument('--gain', type=float)
    ap.add_argument('--scale', type=int, default=4, help='extra reduction of the half-res picture (1 = none)')
    a = ap.parse_args()
    d = M.load(a.folder, a.name)
    cfa = d['cfa'].astype(np.float32)
    H, W = cfa.shape
    r, g1, g2, b = cfa[0::2, 0::2], cfa[0::2, 1::2], cfa[1::2, 0::2], cfa[1::2, 1::2]
    g = 0.5 * (g1 + g2)
    print('shape', cfa.shape, 'raw max', d.get('raw_max'), 'clipped share %.5f' % float(d['clip'].mean()))
    for nm, p in (('R', r), ('G', g), ('B', b)):
        q = np.percentile(p, [1, 10, 50, 90, 99, 99.9, 99.99])
        print(nm, 'pct 1/10/50/90/99/99.9/99.99:', ' '.join('%.0f' % v for v in q), 'mean %.1f' % p.mean())
    rgb = np.stack([r * 2.2, g, b * 1.6], -1)
    if a.crop:
        x, y, w, h = [v // 2 for v in a.crop]
        rgb = rgb[y:y + h, x:x + w]
        s = 1
    else:
        s = a.scale
    if s > 1:
        hh, ww = rgb.shape[0] // s * s, rgb.shape[1] // s * s
        rgb = rgb[:hh, :ww].reshape(hh // s, s, ww // s, s, 3).mean((1, 3))
    gain = a.gain or 0.9 / max(1.0, float(np.percentile(g, 99.5)))
    v = np.clip(rgb * gain, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    Image.fromarray((v * 255 + 0.5).astype(np.uint8)).save(a.out)
    print('gain', gain, 'wrote', a.out, v.shape)


if __name__ == '__main__':
    main()
