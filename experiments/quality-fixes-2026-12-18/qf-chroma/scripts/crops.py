"""qf-chroma: native crops of masters, one display transform for every arm (linear / display white, clipped,
sRGB-coded; `-sat3`: OKLab a, b tripled first), side by side with a 4 px gap, and a 3 x copy (nearest).

    python crops.py --out <dir> --name <stem> --win x,y,s --arm <label>=<master> [--arm ...]
                    [--mirror <label>=<spec>@<raw master>] [--log <render log>] [--white W]

A mirror arm is this lane's Python filter run on the raw master (spec guided:<k>, guided-dark:<k>, smooth:0).
"""
import argparse
import pathlib

import imagecodecs
import numpy as np

import chromalib as L

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--name', required=True)
ap.add_argument('--win', required=True)
ap.add_argument('--arm', action='append', default=[])
ap.add_argument('--mirror', action='append', default=[])
ap.add_argument('--log')
ap.add_argument('--white', type=float)
ap.add_argument('--gain', type=float, default=0.404)
ap.add_argument('--floor', type=float, default=1.33)
ap.add_argument('--dn', type=float, default=14848.0)
a = ap.parse_args()
x, y, s = map(int, a.win.split(','))
out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)
arms = []
for spec in a.arm:
    label, path = spec.split('=', 1)
    arms.append((label, L.read_crop(path, x, y, s).astype(np.float64), path))
for spec in a.mirror:
    label, rest = spec.split('=', 1)
    f, raw = rest.split('@', 1)
    c = L.cam_from_out(a.log)
    pad = 8
    x0, y0 = max(x - pad, 0), max(y - pad, 0)
    cam = (L.read_crop(raw, x0, y0, s + 2 * pad).astype(np.float64) @ c.T).astype(np.float32)
    kind, k = f.split(':')
    o = L.smooth_chroma(cam) if kind == 'smooth' else L.guided(cam, a.dn, a.gain, a.floor, float(k),
                                                                dark_only=kind.startswith('guided-dark'), ratio=kind.endswith('ratio'))
    arms.append((label, (o.astype(np.float64) @ np.linalg.inv(c).T)[y - y0:y - y0 + s, x - x0:x - x0 + s], raw))
white = a.white or L.baseline(arms[0][2])[0]


def img(v, sat):
    if sat:
        l = L.oklab(v)
        l[..., 1:] *= 3
        v = np.maximum(L.from_oklab(l), 0)
    return (L.enc(v / white) * 255 + 0.5).astype(np.uint8)


for sat in (False, True):
    tiles = [img(v, sat) for _, v, _ in arms]
    gap = np.full((s, 4, 3), 255, np.uint8)
    strip = tiles[0]
    for t in tiles[1:]:
        strip = np.concatenate([strip, gap, t], axis=1)
    stem = '%s-x%d-y%d-s%d-%s%s' % (a.name, x, y, s, '-'.join(l for l, _, _ in arms), '-sat3' if sat else '')
    imagecodecs.imwrite(str(out / (stem + '.png')), strip)
    big = np.repeat(np.repeat(strip, 3, axis=0), 3, axis=1)
    imagecodecs.imwrite(str(out / (stem + '-z3.png')), big)
    print(out / (stem + '.png'))
print('display white %.5f (linear / white, clipped, sRGB-coded)' % white)
