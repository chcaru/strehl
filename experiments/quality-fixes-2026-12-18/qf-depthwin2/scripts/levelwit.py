"""qf-depthwin2: line 7c with its exception. The level-moved area (share.py's definition: the export difference's
largest channel, low-passed at sigma 8 px, over 4 codes), split by 128 px tiles into moves towards the registered
in-focus plane (they do not count), moves away from it, and tiles without a witness.

    python -I levelwit.py <today export.avif> <arm export.avif> <today dir> <arm dir> [limit frames, default 8]

Per tile with at least 1 % of its pixels level-moved: today's depth (median of its 16 px cells in the full map),
the nearest of planes 55, 61 and 82 within the limit, registered to today by witness.shift (phase correlation of
log green over 512 px); then the mean luma of the masters over the tile's moved pixels in today, the arm and the
plane. Nearer when |arm - plane| < |today - plane|. Masters are linear and share the scene exposure, so the plane's
level is comparable; a plane carries its own defocused light from other depths, so the test is read per tile.
"""
import sys

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi

R = 'C:/strehl-scratch/impl/qf-review-depthwin'
sys.path.insert(0, R + '/scripts')
from witness import shift  # noqa: E402

PLANES = {55: R + '/work/P55/master.tiff', 61: R + '/work/P61/master.tiff', 82: R + '/work/P82/master.tiff'}
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 128


def avif(p):
    with open(p, 'rb') as f:
        return imagecodecs.avif_decode(f.read())[..., :3].astype(np.float32)


def main():
    ta, aa, td, ad = sys.argv[1:5]
    lim = float(sys.argv[5]) if len(sys.argv) > 5 else 8.0
    A, B = avif(ta), avif(aa)
    d = (B.max(-1) - A.max(-1))
    del A, B
    lvl = np.abs(ndi.gaussian_filter(d, 8)) > 4
    h, w = lvl.shape
    mt = tifffile.memmap(td + '/master.tiff', mode='r')
    ma = tifffile.memmap(ad + '/master.tiff', mode='r')
    assert mt.shape[:2] == (h, w), (mt.shape, (h, w))
    pm = {p: tifffile.memmap(f, mode='r') for p, f in PLANES.items()}
    dep = tifffile.TiffFile(td + '/result.depth.tif').pages[0].asarray().astype(np.float64)
    total = lvl.sum()
    near = away = none = 0
    rows = []
    for ty in range(h // T):
        for tx in range(w // T):
            sl = (slice(ty * T, (ty + 1) * T), slice(tx * T, (tx + 1) * T))
            mv = lvl[sl]
            n = int(mv.sum())
            if n < 0.01 * T * T:
                none += 0
                continue
            dz = np.nanmedian(dep[ty * 8:(ty + 1) * 8, tx * 8:(tx + 1) * 8])
            p = min(PLANES, key=lambda q: abs(q - dz)) if np.isfinite(dz) else None
            if p is None or abs(p - dz) > lim:
                none += n
                continue
            x, y = tx * T, ty * T
            dx, dy, pk = shift(mt, pm[p], x + T // 2, y + T // 2)
            H, W = pm[p].shape[:2]
            if not (0 <= x + dx and x + dx + T <= W and 0 <= y + dy and y + dy + T <= H) or pk < 0.08:
                none += n
                continue
            lt = (np.asarray(mt[sl][..., :3], np.float32) @ LUMA)[mv].mean()
            la = (np.asarray(ma[sl][..., :3], np.float32) @ LUMA)[mv].mean()
            lp = (np.asarray(pm[p][y + dy:y + dy + T, x + dx:x + dx + T][..., :3], np.float32) @ LUMA)[mv].mean()
            if abs(la - lp) < abs(lt - lp):
                near += n
                k = 'nearer'
            else:
                away += n
                k = 'away'
            rows.append((n, x, y, dz, p, pk, lt, la, lp, k))
    print('level-moved area %.4f of the frame (%d px); towards the plane %.4f, away %.4f, no witness %.4f; '
          'counted (away + no witness) %.4f of the frame' % (
              total / lvl.size, total, near / lvl.size, away / lvl.size, none / lvl.size, (away + none) / lvl.size))
    for n, x, y, dz, p, pk, lt, la, lp, k in sorted(rows, reverse=True)[:12]:
        print('  tile (%d,%d) %d px, depth %.1f, P%d peak %.2f: today %.4f arm %.4f plane %.4f -> %s' % (
            x, y, n, dz, p, pk, lt, la, lp, k))


if __name__ == '__main__':
    main()
