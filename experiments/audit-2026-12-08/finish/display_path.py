"""The desktop's zoomed-out view against an antialiased ideal (audit-finish-2026-12-08).

python display_path.py <dump-dir> <out.json> <cx> <cy>

Product path (photo-viewport.rs target_stride + display-region.rs box + GPU sampler, no mips):
for screen scale z (screen px per source px) the CPU box-averages power-of-two bins of
stride s = largest 2^k with 2^k <= 1/z (in linear light, before development), then the GPU
minifies the remaining f = 1/(z s) in [1, 2) with one bilinear tap per screen pixel.
Ideal: Lanczos-3 resize in linear light with the support scaled by the reduction (PIL),
the antialiased reference. Both are sRGB-coded and compared per band (output pixels):
coherent gain of product against ideal and the residual (aliasing + blur) NSR.
Bilinear on gamma-coded bytes in the GPU differs from linear-light bilinear by a small
amount; this models the GPU step in linear light (UNVERIFIED for the shader's exact taps).
Control: z = 1 must give gain 1, nsr 0; z = 0.5 (s = 2, f = 1) is the pure box case.
"""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import fa

d, outp, cx, cy = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rec, meta = fa.load_dump(d, 'rec.f32')
N = 2048
y0, x0 = max(0, cy - N // 2), max(0, cx - N // 2)
lin = np.clip(fa.luma(np.asarray(rec[y0:y0 + N, x0:x0 + N], np.float32)), 0, None)

def product(img, z):
    s = 1
    while s * 2 <= 1.0 / z * 1.01:
        s *= 2
    f = 1.0 / (z * s)
    h, w = img.shape[0] // s, img.shape[1] // s
    boxed = img[:h * s, :w * s].reshape(h, s, w, s).mean(axis=(1, 3))
    oh, ow = int(h / f), int(w / f)
    yy = (np.arange(oh) + 0.5) * f - 0.5
    xx = (np.arange(ow) + 0.5) * f - 0.5
    Y, X = np.meshgrid(yy, xx, indexing='ij')
    return ndi.map_coordinates(boxed, [Y, X], order=1, mode='nearest'), s, f

def ideal(img, shape):
    im = Image.fromarray(img.astype(np.float32), mode='F')
    return np.asarray(im.resize((shape[1], shape[0]), Image.LANCZOS), np.float32)

rows = []
for z in [1.0, 0.75, 0.55, 0.5, 0.4, 0.3, 0.26, 0.25]:
    p, s, f = product(lin, z)
    q = ideal(lin, p.shape)
    pe, qe = fa.srgb_encode(p), fa.srgb_encode(np.clip(q, 0, None))
    m = np.ones(pe.shape, bool); m[:8] = m[-8:] = False; m[:, :8] = m[:, -8:] = False
    t = fa.transfer(qe, pe, m, sigmas=[1, 2, 4])
    rows.append({'z': z, 'stride': s, 'gpu_minify': round(f, 3), 'out': list(p.shape),
                 'band_gain': [round(r['gain'], 3) for r in t], 'band_nsr': [round(r['nsr'], 4) for r in t]})
    print(rows[-1], flush=True)
json.dump({'dump': d, 'crop_origin_xy': [x0, y0], 'size': N, 'rows': rows}, open(outp, 'w'), indent=1)
