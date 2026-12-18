"""Third pass: the coverage scale (`--cover=scale`, the default) against `--cover=crop`.

    python -I cover.py <master scale> <master crop> <label> [<web scale .f32> <web crop .f32>]

The two masters show the same scene; the scale arm is the crop arm's field of view enlarged by 1/k onto the
full plane. With k' = crop width / scale width (the rounding of the rectangle included), a scene point at
crop-arm pixel x sits at scale-arm pixel Ws/2 + (x - Wc/2)/k'. Frequencies are compared in scene units, the
crop arm's pixels: a scale-arm frequency f is f/k' cycles per crop-arm pixel.

1. Detail: luminance radial power spectra (Hann window) of the same scene square in both arms, by scene band,
   each arm normalised by its own 0.05-0.15 band (cancels the region's level and the arms' areas); the ratio
   scale / crop by band.
2. Placebo: the crop arm's square resampled by 1/k' with Catmull-Rom (the gather's kernel) onto the scale
   arm's grid, the same measure. If the default paid a separate resample after the fold, its ratio would
   match the placebo's; if the scale is only composed into the one gather resample, it should not.
3. Noise: the same spectra on the flattest 128-scene-px window of visible picture.
4. Native crops: 300 x 300 of the crop arm and the matching 300/k' of the scale arm, each shown at its own
   native pixels, the same display transform (luminance-preserving: linear / the region's 99.9th percentile,
   clipped, sRGB-coded).
5. Web size (optional): the two Web renditions (long edge 2546, Mitchell, sRGB), the same scene-band
   measure on the matching squares.
"""
import sys

import imagecodecs
import numpy as np
import tifffile

sp, cp, label = sys.argv[1], sys.argv[2], sys.argv[3]
Y = np.array([0.2126, 0.7152, 0.0722], np.float32)
ms, mc = tifffile.memmap(sp, mode='r'), tifffile.memmap(cp, mode='r')
Hs, Ws = ms.shape[:2]
Hc, Wc = mc.shape[:2]
kx, ky = Wc / Ws, Hc / Hs
print(f'{label}: scale arm {Ws}x{Hs}, crop arm {Wc}x{Hc}, k\' = {kx:.5f} (x) {ky:.5f} (y)')


def to_scale(x, y):
    return Ws / 2 + (x - Wc / 2) / kx, Hs / 2 + (y - Hc / 2) / ky


def lum(m, x0, y0, w, h):
    return np.asarray(m[y0:y0 + h, x0:x0 + w], np.float32) @ Y


def cr_resample(img, out_w, out_h, k):
    """Value at crop-arm coordinate (i + 0.5) * k - 0.5 for each output pixel i (an enlargement by 1/k),
    Catmull-Rom, separable, edge clamped."""
    def axis(n_out, n_in):
        pos = (np.arange(n_out) + 0.5) * k - 0.5
        i0 = np.floor(pos).astype(int)
        f = pos - i0
        w = np.stack([-0.5 * f ** 3 + f * f - 0.5 * f, 1.5 * f ** 3 - 2.5 * f * f + 1,
                      -1.5 * f ** 3 + 2 * f * f + 0.5 * f, 0.5 * f ** 3 - 0.5 * f * f], 1)
        idx = np.clip(i0[:, None] + np.arange(-1, 3)[None, :], 0, n_in - 1)
        return idx, w
    ix, wx = axis(out_w, img.shape[1])
    iy, wy = axis(out_h, img.shape[0])
    tmp = (img[:, ix] * wx[None]).sum(-1)
    return (tmp[iy, :] * wy[:, :, None]).sum(1)


def bands(img, scene_per_px):
    n = min(img.shape) // 2 * 2
    p = img[:n, :n] - img[:n, :n].mean()
    win = np.outer(np.hanning(n), np.hanning(n))
    f = np.abs(np.fft.fft2(p * win)) ** 2
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    r = np.hypot(fx, fy) / scene_per_px  # cycles per scene (crop-arm) pixel
    edges = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.45)]
    out = np.array([f[(r >= a) & (r < b)].sum() for a, b in edges])
    return out / out[0]


def compare(name, crop_img, scale_img, placebo_img):
    bc, bs, bp = bands(crop_img, 1.0), bands(scale_img, kx), bands(placebo_img, kx)
    print(f'  {name}: scene band     0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.45 cycles per scene px')
    print('    scale / crop        ' + ' | '.join(f'{q:9.3f}' for q in bs / bc))
    print('    placebo / crop      ' + ' | '.join(f'{q:9.3f}' for q in bp / bc))


# 1-2. detail squares: three centred on textured places of the crop arm
lc_full = np.asarray(mc[::8, ::8], np.float32) @ Y
# The subject: luminance over 5 % of the frame's 99th percentile (the ground is keyed black later and
# its noise is not detail).
subject_level = 0.05 * np.percentile(lc_full, 99)
N = 1024
cands = []
for yy in range(N // 16, lc_full.shape[0] - N // 16, 16):
    for xx in range(N // 16, lc_full.shape[1] - N // 16, 16):
        w = lc_full[yy - N // 16:yy + N // 16, xx - N // 16:xx + N // 16]
        if (w > subject_level).mean() > 0.9:
            cands.append((float(np.abs(np.diff(w, axis=1)).mean() / max(w.mean(), 1e-6)), xx * 8, yy * 8))
cands.sort(reverse=True)
picked = []
for _, x, y in cands:
    if all(abs(x - a) > N or abs(y - b) > N for a, b in picked):
        picked.append((x, y))
    if len(picked) == 3:
        break
for (cx, cy) in picked:
    x0, y0 = cx - N // 2, cy - N // 2
    crop_img = lum(mc, x0, y0, N, N)
    sx, sy = to_scale(x0, y0)
    ns = int(round(N / kx))
    scale_img = lum(ms, int(round(sx)), int(round(sy)), ns, ns)
    placebo = cr_resample(crop_img, ns, ns, kx)
    compare(f'detail square crop-arm ({x0}, {y0}) {N} px', crop_img, scale_img, placebo)
# 3. noise: the flattest 128 px window inside the subject
best = None
for yy in range(8, lc_full.shape[0] - 24, 4):
    for xx in range(8, lc_full.shape[1] - 24, 4):
        w = lc_full[yy:yy + 16, xx:xx + 16]
        if (w > subject_level).mean() < 1.0:
            continue
        e = (np.diff(w, axis=0) ** 2).mean() / w.mean() ** 2
        if best is None or e < best[0]:
            best = (e, xx * 8, yy * 8)
_, fx0, fy0 = best
crop_img = lum(mc, fx0, fy0, 128, 128)
sx, sy = to_scale(fx0, fy0)
ns = int(round(128 / kx))
scale_img = lum(ms, int(round(sx)), int(round(sy)), ns, ns)
compare(f'flattest subject window crop-arm ({fx0}, {fy0}) 128 px (noise)', crop_img, scale_img, cr_resample(crop_img, ns, ns, kx))
# 4. native crops at the first detail square's centre
cx, cy = picked[0]
x0, y0 = cx - 150, cy - 150
c3 = np.asarray(mc[y0:y0 + 300, x0:x0 + 300], np.float32)
sx, sy = to_scale(x0, y0)
n3 = int(round(300 / kx))
s3 = np.asarray(ms[int(round(sy)):int(round(sy)) + n3, int(round(sx)):int(round(sx)) + n3], np.float32)
top = np.percentile(c3 @ Y, 99.9)
enc = lambda v: np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055)
imagecodecs.imwrite(f'{label}-crop-x{x0}-y{y0}-s300.png', (enc(np.clip(c3 / top, 0, 1)) * 255 + 0.5).astype(np.uint8))
imagecodecs.imwrite(f'{label}-scale-x{int(round(sx))}-y{int(round(sy))}-s{n3}.png',
                    (enc(np.clip(s3 / top, 0, 1)) * 255 + 0.5).astype(np.uint8))
print(f'  native crops: crop arm ({x0}, {y0}) 300 px; scale arm ({int(round(sx))}, {int(round(sy))}) {n3} px')
# 5. web size
if len(sys.argv) > 5:
    def load(p):
        w, h = map(int, p.rsplit('-', 1)[1].split('.')[0].split('x'))
        a = np.fromfile(p, '<f4').reshape(h, w, 3)
        return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) @ Y
    ws_, wc_ = load(sys.argv[4]), load(sys.argv[5])
    # web scale factors: each web image is its master reduced by its own ratio
    rs, rc = ws_.shape[1] / Ws, wc_.shape[1] / Wc
    # scene px (crop-arm master px) per web px: crop web 1/rc; scale web k'/rs
    for (cx, cy) in picked[:2]:
        n = 256
        xw, yw = int(cx * rc) - n // 2, int(cy * rc) - n // 2
        a = wc_[yw:yw + n, xw:xw + n]
        sx, sy = to_scale(cx, cy)
        ns = int(round(n * (1 / rc) / (kx / rs)))
        b = ws_[int(sy * rs) - ns // 2:int(sy * rs) - ns // 2 + ns, int(sx * rs) - ns // 2:int(sx * rs) - ns // 2 + ns]
        # bands in the crop arm's web pixels; a scale-arm web pixel is kx * rc / rs of them
        bc, bs = bands(a, 1.0), bands(b, kx * rc / rs)
        print(f'  web size, square at crop-arm ({cx}, {cy}): scale / crop by band of the crop arm web px ' +
              ' | '.join(f'{q:.3f}' for q in bs / bc) + f'  (web widths {ws_.shape[1]} and {wc_.shape[1]})')
