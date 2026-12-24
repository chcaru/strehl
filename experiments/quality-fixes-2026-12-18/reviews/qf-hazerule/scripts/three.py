"""Crops of 400 x 400 native px: default export, rule export, and the captured sharp plane beside them.

    python -B three.py <default avif> <rule avif> <scan folder> <out folder> <name>:<x>,<y>[,<light>] ...        about 5 GB: under locked.py

The first two are the finished exports, one display transform (view.py of the beetle hunt), no resampling. The third is refscan.py's `refc`: per
point the plane with the most fine contrast, from the raws, half size (each px shown as 2 x 2). Its colours go to the export's by three by three numbers
fitted on this crop's mid-tones of the DEFAULT export; it has no restoration, no ground key and no look, so its light is a guide to shape, not a value to compare.
Below: which plane it came from, grey by plane number over the crop's range; a real thing has a smooth patch there, noise has a speckle.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

sys.dont_write_bytecode = True
sys.path[:0] = [str(pathlib.Path(__file__).parents[3] / 'qf-javanicahunt' / 'scripts')]
import view as V  # noqa: E402

m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
a, b = (imagecodecs.avif_decode(pathlib.Path(q).read_bytes()) for q in sys.argv[1:3])
scan, out = pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
R, idx = np.load(scan / 'refc.npy', mmap_mode='r'), np.load(scan / 'cidx.npy', mmap_mode='r')
out.mkdir(parents=True, exist_ok=True)
rep = lambda v: np.repeat(np.repeat(v, 2, 0), 2, 1)  # noqa: E731
bar = np.full((400, 8, 3), 90, np.uint8)
for q in sys.argv[5:]:
    n, at = q.split(':')
    x, y, *g = at.split(',')
    x, y, g = int(x) // 2 * 2, int(y) // 2 * 2, float(g[0]) if g else 1.
    s, h = np.s_[y:y + 400, x:x + 400], np.s_[y // 2:y // 2 + 200, x // 2:x // 2 + 200]
    l, r = LUT[a[s]], LUT[b[s]]
    raw = np.stack([np.array(R[c][h]) for c in range(3)], -1)
    small = l.reshape(200, 2, 200, 2, 3).mean((1, 3))
    k = small.max(-1) > .5
    k = k if k.sum() > 500 else small.max(-1) > 0
    w = 1 / np.maximum(raw[k].sum(-1, keepdims=True), 1e-4)
    M = np.linalg.lstsq(raw[k] * w, small[k] * w, rcond=None)[0]
    i = np.array(idx[h]).astype(np.float32)
    lo, hi = np.percentile(i, (2, 98))
    i = np.repeat((np.clip((i - lo) / max(hi - lo, 1), 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)
    row = np.concatenate([V.show(l, g), bar, V.show(r, g), bar, rep(V.show(raw @ M, g)), bar, rep(i)], 1)
    V.save(row, out / ('%s_x%d_y%d_400x400%s_default_rule_raws_plane.png' % (n, x, y, '' if g == 1 else '_light-x%g' % g)))
    print('%s %d,%d light x%g; planes %d to %d' % (n, x, y, g, lo, hi), flush=True)
