"""What the finished stack and its depth map can do instead of the fold programs (the comparison arms).

    python -B baseline.py lantern <control master> <result.depth.tif> <out.tiff>
    python -B baseline.py sheet   <control master> <result.depth.tif> <out.tiff> <sheet.npy>

lantern  the finished master times lantern.wgsl's gain, read from the depth map instead of from the planes
sheet    the finished master blurred with a disc whose radius follows |depth - last voting plane|, tile by tile
The output is a copy of the control's file with its pixels changed, so `strehl-cli develop` reads it as a master.
"""
import shutil
import sys
import numpy as np
import tifffile
from scipy.ndimage import map_coordinates
from scipy.signal import fftconvolve

PX_PER_PLANE = 1.65      # disc radius in finished pixels for a plane out of focus, read off discs of the sheet picture
GRID = [0, 2, 4, 7, 11, 16, 23, 32, 44, 60, 80, 105]


def at(a, y0, y1, x0, x1, h, w):
    y = (np.arange(y0, y1) + .5) / h * a.shape[0] - .5
    x = (np.arange(x0, x1) + .5) / w * a.shape[1] - .5
    return map_coordinates(a, np.meshgrid(y, x, indexing='ij'), order=1, mode='nearest').astype('f4')


def disc(g):
    y, x = np.mgrid[-g - 1:g + 2, -g - 1:g + 2]
    k = np.clip(g + .5 - np.hypot(x, y), 0, 1).astype('f4')
    return k / k.sum()


def main(kind, master, depth, out, sheet=None):
    assert 'tb3-engine-ports' in out
    shutil.copyfile(master, out)
    src = tifffile.memmap(master, mode='r')
    dst = tifffile.memmap(out, mode='r+')
    with tifffile.TiffFile(depth) as t:
        d = np.nan_to_num(t.pages[0].asarray()).astype('f4')
    last = np.load(sheet)[0, 0] if sheet else None
    h, w = src.shape[:2]
    step, m = 1056, GRID[-1] + 2
    for y in range(0, h, step):
        for x in range(0, w, step):
            y1, x1 = min(y + step, h), min(x + step, w)
            D = at(d, y, y1, x, x1, h, w)
            if kind == 'lantern':
                s = np.clip((D - 62) / 26, 0, 1)
                dst[y:y1, x:x1] = src[y:y1, x:x1] * (1 + 5 * (1 - s * s * (3 - 2 * s)))[..., None]
                continue
            r = np.maximum(D - at(last, y, y1, x, x1, h, w), 0) * PX_PER_PLANE
            if r.max() < 0.5:
                continue
            ys = np.clip(np.arange(y - m, y1 + m), 0, h - 1)
            xs = np.clip(np.arange(x - m, x1 + m), 0, w - 1)
            im = np.asarray(src[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1])[ys - ys[0]][:, xs - xs[0]]
            acc = np.zeros((y1 - y, x1 - x, 3), 'f4')
            for i, g in enumerate(GRID):
                lo = GRID[i - 1] if i else -1
                hi = GRID[i + 1] if i + 1 < len(GRID) else 1e9
                a = np.clip(np.where(r <= g, (r - lo) / (g - lo), (hi - r) / (hi - g)), 0, 1).astype('f4')
                if not a.any():
                    continue
                for c in range(3):
                    b = im[..., c] if g == 0 else fftconvolve(im[..., c], disc(g), mode='same')
                    acc[..., c] += b[m:-m, m:-m].astype('f4') * a
            dst[y:y1, x:x1] = acc
    dst.flush()


main(*sys.argv[1:])
