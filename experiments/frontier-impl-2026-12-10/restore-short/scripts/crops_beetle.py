"""Lane restore-short (from crops.py, for the peak-test job): native crops, the beetle thinned to step 27 as installed | with STREHL_DEPTH_PEAK_FOCUS=on | the whole, one display transform.

  python -I crops.py <pictures dir>

Masters (C:/strehl-scratch/impl/restore-short/out/<tag>/master.tiff): pf-off-a1-k3 (night 5's A1 at every 3rd plane,
step 27, as installed: not restored), pf-on-a1-k3 (the same with STREHL_DEPTH_PEAK_FOCUS=on: restored), pf-on-a1-all
(A1 whole, step 9: restored). The two step-27 masters share their frame; the whole is placed on them by a whole-pixel
shift from phase correlation over each crop (no resampling). One display transform for all: the whole's subject
99.5th-percentile luminance to 0.9, the sRGB curve, 8 bits. Crops 384 px, native. The rules below say off-wK2w /
cure-wK2w / c10-wWw; read A / B / C.

Places, chosen by rule on the masters before looking:
1. detail: the 384 px window (on a 128 px grid) where cure-wK2w differs most from off-wK2w in green (sum of squares);
2. outline: the window around the pixel where cure-wK2w falls furthest below off-wK2w relative to the local level, 1
   to 3 px outside the subject (the darkest ring candidate);
3. glint: the window around the brightest green sample of off-wK2w that is a local peak at least 4 times its 15 px
   median.
Writes <n>-<name>.png and .json (origins in each master's own pixels, sizes, the gain, the shift).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import binary_dilation, binary_erosion, distance_transform_edt, maximum_filter, \
    median_filter, uniform_filter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'step-thin' / 'scripts'))
import tiles as TL  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/impl/restore-short/out')
S = 384
TAGS = ['pf-off-a1-k3', 'pf-on-a1-k3', 'pf-on-a1-all']
LABELS = ['A: step 27 (0.6 of the width), as installed (not restored)', 'B: step 27, STREHL_DEPTH_PEAK_FOCUS=on (restored, own fit 0.408)',
          'C: step 9, the whole (restored, own fit 0.476)']


def load(tag):
    return tifffile.imread(str(OUT / tag / 'master.tiff')).astype(np.float32)[..., :3]


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def main(pics):
    pics = pathlib.Path(pics)
    pics.mkdir(parents=True, exist_ok=True)
    A, B, C = (load(t) for t in TAGS)
    h, w = A.shape[:2]
    lum = C @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    gain = float(0.9 / np.percentile(lum[lum > np.percentile(lum, 50)], 99.5))
    d = (B[..., 1] - A[..., 1]) ** 2
    best, at = -1.0, (0, 0)
    for y in range(128, h - S - 128, 128):
        for x in range(128, w - S - 128, 128):
            v = float(d[y:y + S, x:x + S].sum())
            if v > best:
                best, at = v, (y, x)
    places = [('detail', at)]
    U = A.mean(2)
    top = np.percentile(U[::4, ::4], 99)
    s = U > 0.08 * top
    s = binary_erosion(binary_dilation(s, iterations=4), iterations=4)
    dout = distance_transform_edt(~s)
    ring = (dout >= 1) & (dout <= 3)
    num = uniform_filter(np.where(s, U, 0).astype(np.float32), 15)
    den = uniform_filter(s.astype(np.float32), 15)
    lvl = num / np.maximum(den, 1e-6)
    rel = np.where(ring, (B.mean(2) - U) / np.maximum(lvl, 1e-6), 0)
    rel[:S, :] = 0
    rel[-S:, :] = 0
    rel[:, :S] = 0
    rel[:, -S:] = 0
    py, px = np.unravel_index(int(np.argmin(rel)), rel.shape)
    places.append(('outline', (int(py) - S // 2, int(px) - S // 2)))
    g = A[..., 1]
    sm = uniform_filter(g, 3)
    peak = (sm == maximum_filter(sm, 25)) & (sm >= 4 * median_filter(sm, 15))
    peak[:S, :] = False
    peak[-S:, :] = False
    peak[:, :S] = False
    peak[:, -S:] = False
    gy, gx = np.unravel_index(int(np.argmax(np.where(peak, sm, 0))), sm.shape)
    places.append(('glint', (int(gy) - S // 2, int(gx) - S // 2)))
    for n, (name, (y, x)) in enumerate(places, 1):
        sy, sx, pk = TL.phase_shift(A[y + 64:y + 320, x + 64:x + 320, 1].astype(np.float64),
                                    C[y + 64:y + 320, x + 64:x + 320, 1].astype(np.float64))
        iy, ix = int(round(sy)), int(round(sx))
        cuts = [A[y:y + S, x:x + S], B[y:y + S, x:x + S], C[y + iy:y + iy + S, x + ix:x + ix + S]]
        gap = np.full((S, 4, 3), 255, np.uint8)
        row = []
        for k, c in enumerate(cuts):
            row.append((srgb(c * gain) * 255 + 0.5).astype(np.uint8))
            if k < 2:
                row.append(gap)
        Image.fromarray(np.concatenate(row, 1)).save(pics / ('%d-beetle-%s.png' % (n, name)))
        meta = dict(place=name, panels=LABELS, masters=TAGS, size=S, gain=gain,
                    origins=[[y, x], [y, x], [y + iy, x + ix]], shift_of_C=[sy, sx], shift_peak=pk,
                    transform='linear master x gain, sRGB curve, 8 bit, native (no resampling)')
        (pics / ('%d-beetle-%s.json' % (n, name))).write_text(json.dumps(meta, indent=1) + '\n')
        print(n, name, 'origin', (y, x), 'C shift', (round(sy, 2), round(sx, 2)), 'peak %.2f' % pk)


if __name__ == '__main__':
    main(sys.argv[1])
