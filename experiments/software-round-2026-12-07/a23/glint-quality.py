"""Glint cores and highlight texture in linear masters rendered under each arm.

  python glint-quality.py <out dir> <name=master.tiff> ...   (the first arm is the reference)

Where the companions are consumed (the brightest 0.5 % of the reference's luminance, dilated by
2 px: glint cores and their rims), per 256 px tile holding at least 200 such pixels:
  chroma_hp  mean squared high-pass (minus a 5 x 5 box mean) of log(R/G) and log(B/G): members
             placed apart put opposite colour fringes on a glint's two sides, so misplacement
             raises it;
  luma_hp    mean squared Laplacian of luminance over the tile's mean luminance squared (sharpness
             of the cores; misplacement blurs them).
Per arm against the reference: the median over tiles of the ratio, and the tiles where it is lower.
Panels: the 8 tiles (of those) where the reference and the second arm differ most in luminance,
each arm side by side at native resolution (no resampling), one asinh display transform per tile
from the reference tile's p99.5, written with the tile origin in the file name.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

TILE = 256


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    arms = [a.split('=', 1) for a in sys.argv[2:]]
    names = [n for n, _ in arms]
    imgs = [tifffile.memmap(p) for _, p in arms]
    ref = np.asarray(imgs[0][..., :3], dtype=np.float32)
    L = lum(ref)
    h, w = L.shape
    # GQ_QUANTILE / GQ_MIN: a higher cut reaches the sites only the shortest rung serves.
    thr = np.quantile(L[::4, ::4], float(os.environ.get('GQ_QUANTILE', '0.995')))
    mask = ndimage.binary_dilation(L >= thr, iterations=2)
    tiles = []
    for ty in range(64, h - TILE - 64, TILE):
        for tx in range(64, w - TILE - 64, TILE):
            if mask[ty:ty + TILE, tx:tx + TILE].sum() >= int(os.environ.get('GQ_MIN', '200')):
                tiles.append((ty, tx))
    print('threshold', thr, 'tiles', len(tiles), flush=True)

    def metrics(a, ty, tx):
        t = a[ty:ty + TILE, tx:tx + TILE].astype(np.float64)
        m = mask[ty:ty + TILE, tx:tx + TILE]
        g = np.maximum(t[..., 1], 1e-6)
        u = np.log(np.maximum(t[..., 0], 1e-6) / g)
        v = np.log(np.maximum(t[..., 2], 1e-6) / g)
        hp = lambda x: x - ndimage.uniform_filter(x, 5)  # noqa: E731
        ch = (hp(u) ** 2 + hp(v) ** 2)[m].mean()
        lt = lum(t)
        lap = ndimage.laplace(lt)
        lh = (lap ** 2)[m].mean() / max(lt[m].mean() ** 2, 1e-12)
        return ch, lh

    res = {n: [] for n in names}
    diffs = []
    arrs = [np.asarray(im[..., :3]) for im in imgs]
    for ty, tx in tiles:
        for n, a in zip(names, arrs):
            res[n].append(metrics(a, ty, tx))
        if len(arrs) > 1:
            d = np.abs(lum(arrs[1][ty:ty + TILE, tx:tx + TILE].astype(np.float32)) - L[ty:ty + TILE, tx:tx + TILE]).sum()
            diffs.append(d)
    base = np.array(res[names[0]])
    summary = {'tiles': len(tiles), 'threshold': float(thr)}
    for n in names[1:]:
        r = np.array(res[n]) / base
        summary[n] = {'chroma_hp_ratio_median': round(float(np.median(r[:, 0])), 4),
                      'chroma_hp_lower_tiles': int((r[:, 0] < 1).sum()),
                      'luma_hp_ratio_median': round(float(np.median(r[:, 1])), 4),
                      'luma_hp_higher_tiles': int((r[:, 1] > 1).sum()),
                      'identical_tiles': int(((np.abs(r - 1) < 1e-9).all(1)).sum())}
    print(json.dumps(summary, indent=1))
    json.dump(summary, open(out / 'glint-quality.json', 'w'), indent=1)
    if diffs:
        for rank, i in enumerate(np.argsort(diffs)[::-1][:8]):
            ty, tx = tiles[i]
            s = np.percentile(L[ty:ty + TILE, tx:tx + TILE], 99.5)
            panels = []
            for a in arrs:
                t = a[ty:ty + TILE, tx:tx + TILE].astype(np.float32)
                d = np.arcsinh(4 * np.maximum(t, 0) / s) / np.arcsinh(4.0)
                panels.append((np.clip(d, 0, 1) * 255).astype(np.uint8))
                panels.append(np.full((TILE, 4, 3), 128, np.uint8))
            Image.fromarray(np.concatenate(panels[:-1], 1)).save(
                out / ('tile%d-y%d-x%d-%s.png' % (rank, ty, tx, '-'.join(names))))


if __name__ == '__main__':
    main()
