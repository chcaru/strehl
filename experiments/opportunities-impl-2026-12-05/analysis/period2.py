"""Period-2 amplitudes that a smooth ramp cannot fake (the zipper metric).

amp(C): column, row, checker amplitude maps: the demodulated second difference
  column = (-1)^x * ([-1/4, 1/2, -1/4] along x) C     an alternation a(-1)^x reads a; a + g x reads 0
This replaces zipper-self.py, whose mean((-1)^x C) reads -g/2 on a ramp of slope g per photosite:
a clean exponential falloff of 16 % per photosite read +8 % "alternation" (run `control`).
Blind spot: on a sharp real edge or a thin line the second difference is the structure itself, so a
block on a glint reads high in every arm; decide those with crops.
Masters are read from <scratch>/out/<tag>/master.tiff (render.py --keep).

  python p2.py control                         the metric's control
  python p2.py box <tag> x0 y0 x1 y1 [...]     amplitudes of a master box (per channel, of level)
  python p2.py map <tag> [--block 16]          whole-frame census: blocks by relative amplitude
"""
import gc
import sys

import numpy as np
from scipy import ndimage as ndi

OUT = 'C:/strehl-scratch/impl-2026-12-05/out/'
K = np.array([-0.25, 0.5, -0.25], np.float32)


def amp(C, origin=(0, 0)):
    h, w = C.shape
    sx = np.where((np.arange(w) + origin[0]) % 2 == 0, 1.0, -1.0).astype(np.float32)[None, :]
    sy = np.where((np.arange(h) + origin[1]) % 2 == 0, 1.0, -1.0).astype(np.float32)[:, None]
    hx = ndi.convolve1d(C, K, axis=1, mode='nearest')
    hy = ndi.convolve1d(C, K, axis=0, mode='nearest')
    hxy = ndi.convolve1d(hx, K, axis=0, mode='nearest')
    return hx * sx, hy * sy, hxy * sx * sy


def load(tag, box=None):
    import tifffile
    mm = tifffile.memmap(OUT + tag + '/master.tiff')
    if box is None:
        a = np.array(mm, np.float32)
    else:
        x0, y0, x1, y1 = box
        a = np.array(mm[y0:y1, x0:x1], np.float32)
    del mm
    gc.collect()
    return a


def box_line(tag, box, pad=8):
    x0, y0, x1, y1 = box
    a = load(tag, (x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    out = []
    for c in range(3):
        col, row, chk = amp(a[..., c], (x0 - pad, y0 - pad))
        sl = (slice(pad, -pad), slice(pad, -pad))
        lv = float(a[..., c][sl].mean())
        out.append((lv, col[sl].mean() / lv, row[sl].mean() / lv, chk[sl].mean() / lv,
                    float(np.abs(ndi.uniform_filter(col, 8)[sl]).mean() / lv),
                    float(np.abs(ndi.uniform_filter(row, 8)[sl]).mean() / lv)))
    return out


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'control':
        x = np.arange(64, dtype=np.float32)[None, :].repeat(64, 0)
        for name, C in (('flat 1.0', np.ones((64, 64), np.float32)),
                        ('ramp 16 %/px of mean', 1.0 + 0.16 * (x - 31.5) / 1.0 * 0.03125),
                        ('exp falloff 16 %/px', np.exp(-0.16 * x).astype(np.float32)),
                        ('flat + 5 % column', 1.0 + 0.05 * np.where(x % 2 == 0, 1, -1)),
                        ('exp falloff + 5 % column', np.exp(-0.16 * x) * (1.0 + 0.05 * np.where(x % 2 == 0, 1, -1)))):
            C = C.astype(np.float32)
            old = float((C * np.where(np.arange(64) % 2 == 0, 1, -1)[None, :]).mean() / C.mean())
            col, row, chk = amp(C)
            sl = (slice(4, -4), slice(4, -4))
            # relative, per site (the level varies across an exponential)
            new = float((col[sl] / C[sl]).mean())
            print('%-28s old metric %+.4f   new column %+.4f  row %+.4f  checker %+.4f'
                  % (name, old, new, float((row[sl] / C[sl]).mean()), float((chk[sl] / C[sl]).mean())))
    elif mode == 'box':
        tag = sys.argv[2]
        v = [int(t) for t in sys.argv[3:]]
        for i in range(0, len(v), 4):
            box = v[i:i + 4]
            print(tag, box)
            for n, r in zip('RGB', box_line(tag, box)):
                print('   %s level %8.4f  column %+.4f row %+.4f checker %+.4f | mean |8px-coherent| column %.4f row %.4f'
                      % (n, *r))
    elif mode == 'map':
        tag = sys.argv[2]
        blk = int(sys.argv[sys.argv.index('--block') + 1]) if '--block' in sys.argv else 16
        a = load(tag)
        h, w, _ = a.shape
        hh, ww = h // blk, w // blk
        res = {}
        for c, n in enumerate('RGB'):
            C = a[..., c]
            lv = C[:hh * blk, :ww * blk].reshape(hh, blk, ww, blk).mean((1, 3))
            for kind, m in zip(('column', 'row', 'checker'), amp(C)):
                b = m[:hh * blk, :ww * blk].reshape(hh, blk, ww, blk).mean((1, 3))
                res[(n, kind)] = b / np.maximum(lv, 1e-3)
            del C
        np.save(OUT + tag + '/p2map.npy', np.stack([res[(n, k)] for n in 'RGB' for k in ('column', 'row', 'checker')]))
        print(tag, 'blocks of %d px over 3 %% / 6 %% / 12 %% of level (|coherent amplitude|):' % blk)
        for n in 'RGB':
            for kind in ('column', 'row', 'checker'):
                r = np.abs(res[(n, kind)])
                print('   %s %-7s %6d %6d %6d' % (n, kind, (r > .03).sum(), (r > .06).sum(), (r > .12).sum()))
        g = np.maximum(np.abs(res[('G', 'column')]), np.abs(res[('G', 'row')]))
        idx = np.argsort(g.ravel())[::-1][:12]
        print('   worst green blocks (x, y, column, row):',
              [(int(i % ww) * blk, int(i // ww) * blk, round(float(res[('G', 'column')].ravel()[i]), 3),
                round(float(res[('G', 'row')].ravel()[i]), 3)) for i in idx])
