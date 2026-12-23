"""Native crops of two finished HDR exports side by side: default left, the rule right, 8 px of grey between.

    python -B cropsheet.py <default avif> <rule avif> <out folder> <name>:<x>,<y>[,<gain>] ...          400 x 400 px each; under the lock (6 GB)

One display transform for both (view.py of qf-javanicahunt: light to nits, a shoulder from half white, nothing to 1000 nits clips), no resampling. `gain`
multiplies the light of both first; the file's name says so.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

sys.dont_write_bytecode = True
sys.path[:0] = [str(pathlib.Path(__file__).parents[2] / 'qf-javanicahunt' / 'scripts')]
import view as V  # noqa: E402

m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
a, b = (imagecodecs.avif_decode(pathlib.Path(q).read_bytes()) for q in sys.argv[1:3])
assert a.shape == b.shape and a.dtype == np.uint16 and a.max() < 1024, (a.shape, b.shape, a.dtype)
print('size', a.shape)
out = pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
for q in sys.argv[4:]:
    n, at = q.split(':')
    x, y, *g = at.split(',')
    x, y, g = int(x), int(y), float(g[0]) if g else 1.
    s = np.s_[y:y + 400, x:x + 400]
    l, r = LUT[a[s]], LUT[b[s]]
    V.save(np.concatenate([V.show(l, g), np.full((400, 8, 3), 90, np.uint8), V.show(r, g)], 1), out / ('%s_x%d_y%d_400x400%s_default-left_rule-right.png' % (n, x, y, '' if g == 1 else '_light-x%g' % g)))
    ll, lr = l @ V.LUM, r @ V.LUM
    print('%-14s %d,%d nits: default median %.2f, 99 %% %.1f | rule median %.2f, 99 %% %.1f | under 0.01 nits %d, %d px' % (n, x, y, np.median(ll), np.percentile(ll, 99), np.median(lr), np.percentile(lr, 99), (ll < .01).sum(), (lr < .01).sum()))
