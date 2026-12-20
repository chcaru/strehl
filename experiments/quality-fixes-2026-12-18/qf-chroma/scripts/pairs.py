"""qf-chroma: crops of finished pictures (rule 57 and the owner's pairs). Each panel shows the file's own 10-bit
PQ codes scaled to 8 bit, no tone mapping, the same for every panel (the qf-fusion review's convention), side by
side with a 4 px white gap; a 3 x copy (nearest) beside each.

    python pairs.py --out <dir> --name <stem> --win x,y,s [--scale f] --file <label>=<avif or web png> ...
    python pairs.py --zeros <default.avif> <arm.avif>     (line 4 in the export: all-zero pixels kept?)
    python pairs.py --diff <a.avif> <b.avif> [--win x,y,s]  (code differences, whole file or a window)

`--scale` maps master coordinates to the file (the Web file: 2546 / the master's long edge).
"""
import argparse
import pathlib
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'quality-hunt-2026-12-18' / 'qh-atlas' / 'scripts'))
from atlas import load_avif  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--out')
ap.add_argument('--name')
ap.add_argument('--win')
ap.add_argument('--scale', type=float, default=1.0)
ap.add_argument('--file', action='append', default=[])
ap.add_argument('--zeros', nargs=2)
ap.add_argument('--diff', nargs=2)
a = ap.parse_args()

if a.zeros:
    d, g = (load_avif(p) for p in a.zeros)
    z = (d == 0).all(axis=-1)
    zg = (g == 0).all(axis=-1)
    print('all-zero pixels: default %d, arm %d; default zeros that are not zero in the arm %d (max code there %d); '
          'arm zeros not zero in the default %d' % (z.sum(), zg.sum(), (z & ~zg).sum(),
                                                    int(g[z & ~zg].max()) if (z & ~zg).any() else 0, (zg & ~z).sum()))
    sys.exit()
if a.diff:
    p, q = (load_avif(f).astype(np.int32) for f in a.diff)
    if a.win:
        x, y, s = map(int, a.win.split(','))
        p, q = p[y:y + s, x:x + s], q[y:y + s, x:x + s]
    d = np.abs(p - q).max(axis=-1)
    print('%s vs %s: %d px; code difference max %d, share >= 4: %.4f, share >= 16: %.5f, mean %.3f' % (
        a.diff[0], a.diff[1], d.size, d.max(), (d >= 4).mean(), (d >= 16).mean(), d.mean()))
    sys.exit()
x, y, s = map(int, a.win.split(','))
fx, fy, fs = round(x * a.scale), round(y * a.scale), max(round(s * a.scale), 8)
tiles = []
for spec in a.file:
    label, path = spec.split('=', 1)
    code = load_avif(path)
    crop = code[fy:fy + fs, fx:fx + fs, :3].astype(np.float64)
    tiles.append((label, np.clip(crop / 1023.0 * 255 + 0.5, 0, 255).astype(np.uint8)))
gap = np.full((fs, 4, 3), 255, np.uint8)
strip = tiles[0][1]
for _, t in tiles[1:]:
    strip = np.concatenate([strip, gap, t], axis=1)
out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)
stem = '%s-x%d-y%d-s%d-%s' % (a.name, fx, fy, fs, '-'.join(l for l, _ in tiles))
imagecodecs.imwrite(str(out / (stem + '.png')), strip)
imagecodecs.imwrite(str(out / (stem + '-z3.png')), np.repeat(np.repeat(strip, 3, axis=0), 3, axis=1))
print(out / (stem + '.png'))
