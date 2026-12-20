"""qf-depthwin2: line 11 read per tile with the in-focus-plane witness (the reviewer's noisecorr.py test).

    python -I noisewit2.py <today dir> <arm dir> <audit tiles.npz> [max |depth - plane| frames, default 8]

Takes the smooth lit tiles (audit.py's smoothest tenth) whose band-1 ratio arm/today is over 2, finds each tile's
depth in today's full depth map (median over its four 16 px cells), and the nearest witness plane of 55, 61 and 82. A tile
within the limit of a plane is read with noisecorr.py: texture when the arm correlates with the plane more than
today does and well above the null; noise when the arm's correlation is no higher than today's. Tiles further from
every plane than the limit have no witness and are counted apart.
"""
import re
import subprocess
import sys

import numpy as np
import tifffile

R = 'C:/strehl-scratch/impl/qf-review-depthwin'
PLANES = {55: R + '/work/P55/master.tiff', 61: R + '/work/P61/master.tiff', 82: R + '/work/P82/master.tiff'}
T = 64


def main():
    today, arm, tiles = sys.argv[1:4]
    lim = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0
    z = np.load(tiles)
    mt, b1t, b1a = z['mt'], z['b1t'], z['b1a']
    lit = mt > 0.01
    rel = np.where(lit, b1t / np.maximum(mt, 1e-9), np.inf)
    smooth = lit & (rel <= np.percentile(rel[lit], 10))
    r1 = b1a / np.maximum(b1t, 1e-12)
    sel = smooth & (r1 > 2)
    dep = tifffile.TiffFile(today + '/result.depth.tif').pages[0].asarray().astype(np.float64)
    by = {p: [] for p in PLANES}
    far = 0
    for ty, tx in zip(*np.nonzero(sel)):
        d = np.nanmedian(dep[ty * 4:(ty + 1) * 4, tx * 4:(tx + 1) * 4])  # depth cells are 16 output px
        p = min(PLANES, key=lambda q: abs(q - d))
        if abs(p - d) <= lim:
            by[p].append((tx * T, ty * T, d, r1[ty, tx]))
        else:
            far += 1
    print('smooth tiles over 2: %d; within %.0f frames of a witness plane: %d; no witness: %d' % (
        sel.sum(), lim, sum(len(v) for v in by.values()), far))
    pat = re.compile(r'tile \((\d+), (\d+)\).*rms today ([\d.]+) arm ([\d.]+) plane ([\d.]+); correlation '
                     r'arm-plane (-?[\d.]+), today-plane (-?[\d.]+), null (-?[\d.]+)')
    tex = noi = und = 0
    for p, lst in by.items():
        if not lst:
            continue
        specs = ['%d,%d' % (x, y) for x, y, _, _ in lst]
        out = subprocess.run([sys.executable, '-I', R + '/scripts/noisecorr.py', today + '/master.tiff',
                              arm + '/master.tiff', PLANES[p]] + specs, capture_output=True, text=True).stdout
        for (x, y, d, r), mm in zip(lst, pat.finditer(out)):
            ca, ct, cn = float(mm.group(6)), float(mm.group(7)), float(mm.group(8))
            if ca >= ct + 0.05 and ca >= cn + 0.2:
                k = 'texture'
                tex += 1
            elif ca <= ct + 0.02:
                k = 'noise'
                noi += 1
            else:
                k = 'undetermined'
                und += 1
            print('  P%d tile (%d,%d) depth %.1f ratio %.2f: arm %.2f today %.2f null %.2f -> %s' % (
                p, x, y, d, r, ca, ct, cn, k))
    print('witnessed: texture %d, noise %d, undetermined %d' % (tex, noi, und))


if __name__ == '__main__':
    main()
