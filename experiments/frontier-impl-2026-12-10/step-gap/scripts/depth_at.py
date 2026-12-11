"""Lane step-gap: each structure's focus depth from the dense render's own depth map.

  python -I depth_at.py <structures.json> <out.json>

out/dense-rs/result.depth.tif (STREHL_DEPTH_MAP=on, restoration on, all 151 planes): page 0 = focus as a fractional
index into the 151 folded frames, page 1 = the peak's contrast (0 where filled from neighbours). Cells are 8 plane px
= 16 sensor px, origin 0. The dense render's pixels are sensor px, and the dense restored and unrestored renders share
one alignment (same frames, same solve), so a segment's pixels index the map directly.
Per structure: the cells under every pixel of the segment (each counted once), those with contrast > 0; z* = the
contrast-weighted median of focus, in focus units (59524 + 4 x index); spread = the weighted 10th to 90th percentile.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')


def wq(v, w, q):
    o = np.argsort(v)
    c = np.cumsum(w[o]) / w.sum()
    return float(v[o][np.searchsorted(c, q)])


def main(spec_path, out_path):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    pages = tifffile.imread(str(SCR / 'out' / 'dense-rs' / 'result.depth.tif'))
    focus, contrast = pages[0], pages[1]
    out = {}
    for name, s in spec.items():
        y0, x0, y1, x1 = s['seg']
        n = int(np.hypot(y1 - y0, x1 - x0))
        t = np.linspace(0, 1, n)
        cells = sorted({(int((y0 + (y1 - y0) * u) // 16), int((x0 + (x1 - x0) * u) // 16)) for u in t})
        f = np.array([focus[c] for c in cells], float)
        w = np.array([contrast[c] for c in cells], float)
        ok = w > 0
        if ok.sum() == 0:
            out[name] = dict(z=None, cells=len(cells), confident=0)
            print(name, 'no confident cell')
            continue
        z = 59524 + 4 * wq(f[ok], w[ok], 0.5)
        lo, hi = 59524 + 4 * wq(f[ok], w[ok], 0.1), 59524 + 4 * wq(f[ok], w[ok], 0.9)
        out[name] = dict(z=z, p10=lo, p90=hi, cells=len(cells), confident=int(ok.sum()), kind=s.get('kind'),
                         over=s.get('over'))
        print('%s %-5s %-6s z* %.0f (10-90 %%: %.0f..%.0f) from %d of %d cells' % (
            name, s.get('kind'), s.get('over'), z, lo, hi, ok.sum(), len(cells)))
    pathlib.Path(out_path).write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
