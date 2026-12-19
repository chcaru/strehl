"""Hunt for a regression from re-stacking: old master against fresh master, per 256 px tile.

  python -I regress.py <old master.tiff> <new master.tiff> [top]
  python -I regress.py --control

Per tile, on BT.709 luminance: L (median), the fine band F = mean |Y - gauss(Y, 1.5)| (detail plus noise), and
the chroma speckle C = mean |(R-G) - gauss(R-G, 1.5)| + |(B-G) - gauss(B-G, 1.5)|. Ratios new/old. A tile is
listed when F falls by more than a fifth on a lit tile (softer), when F rises by more than half on a dark tile
(noisier), or when C rises by more than half (colour speckle). Tiles are compared at the same place; the two
renders' framings can differ by a few pixels, which moves edges inside a tile but not its statistics much.
Fooled by: a changed framing or crop (all ratios move together; check the median ratio first), and by a
changed exposure (L ratio away from 1).
"""
import sys

import numpy as np
from scipy import ndimage as ndi

T = 256
K = np.array([0.2126, 0.7152, 0.0722], np.float32)


def stats(a):
    y = a @ K
    f = np.abs(y - ndi.gaussian_filter(y, 1.5)).mean()
    c = 0.0
    for ch in (0, 2):
        d = a[..., ch] - a[..., 1]
        c += np.abs(d - ndi.gaussian_filter(d, 1.5)).mean()
    return float(np.median(y)), float(f), float(c)


def compare(old, new, top=12, label=''):
    H, W = old.shape[:2]
    rows = []
    for ty in range(0, H - T + 1, T):
        o_strip = np.asarray(old[ty:ty + T]).astype(np.float32)
        n_strip = np.asarray(new[ty:ty + T]).astype(np.float32)
        for tx in range(0, W - T + 1, T):
            lo, fo, co = stats(o_strip[:, tx:tx + T])
            ln, fn, cn = stats(n_strip[:, tx:tx + T])
            rows.append((tx, ty, lo, ln, fo, fn, co, cn))
    r = np.array(rows, np.float64)
    lit = r[:, 2] > 0.02
    fr = r[:, 5] / np.maximum(r[:, 4], 1e-9)
    cr = r[:, 7] / np.maximum(r[:, 6], 1e-9)
    lr = r[:, 3] / np.maximum(r[:, 2], 1e-9)
    print('%s tiles %d (lit %d); median ratios new/old: level %.3f fine band %.3f (lit %.3f) chroma speckle %.3f'
          % (label, len(r), int(lit.sum()), np.median(lr), np.median(fr), np.median(fr[lit]) if lit.any() else 0,
             np.median(cr)))
    softer = np.nonzero(lit & (fr < 0.8))[0]
    noisier = np.nonzero(~lit & (fr > 1.5))[0]
    speck = np.nonzero(cr > 1.5)[0]
    for name, idx, key in (('softer (lit, fine band < 0.8x)', softer, fr),
                           ('noisier (dark, fine band > 1.5x)', noisier, fr),
                           ('colour speckle > 1.5x', speck, cr)):
        order = idx[np.argsort(key[idx])] if 'softer' in name else idx[np.argsort(-key[idx])]
        print('  %s: %d tiles%s' % (name, len(idx), '' if len(idx) else ''))
        for i in order[:top]:
            tx, ty, lo, ln, fo, fn, co, cn = r[i]
            print('    tile (%d,%d) level %.4f->%.4f fine %.5f->%.5f (%.2fx) chroma %.5f->%.5f (%.2fx)' % (
                tx, ty, lo, ln, fo, fn, fn / max(fo, 1e-9), co, cn, cn / max(co, 1e-9)))


if sys.argv[1] == '--control':
    rng = np.random.default_rng(1)
    grey = ndi.gaussian_filter(rng.random((1024, 1024)).astype(np.float32) * 0.3, 0.7)
    base = np.repeat(grey[..., None], 3, -1) + rng.normal(0, 0.003, (1024, 1024, 3)).astype(np.float32)
    soft = base.copy()
    soft[256:512, 256:512] = ndi.gaussian_filter(base[256:512, 256:512], (1.5, 1.5, 0))
    compare(base, soft, 4, 'control: one tile blurred (sigma 1.5) ->')
    sp = base.copy()
    sp[512:768, 0:256, 2] += rng.normal(0, 0.05, (256, 256)).astype(np.float32)
    compare(base, sp, 4, 'control: blue noise added to one tile ->')
    sys.exit()
import tifffile  # noqa: E402

old = tifffile.memmap(sys.argv[1])
new = tifffile.memmap(sys.argv[2])
compare(old, new, int(sys.argv[3]) if len(sys.argv) > 3 else 12, '%s vs %s:' % (sys.argv[1], sys.argv[2]))
