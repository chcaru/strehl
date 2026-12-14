"""The owner's A/B for D5 (review of lane finish-export): crops of the owner's own Web preset
(AVIF, Rec.2020 HDR, quality 100, speed 0, long edge 2546, Mitchell, sharpening 0.5 / 0.8 / 0.016,
read from %LOCALAPPDATA%\\Strehl\\export-presets.json) as written today, as written with
STREHL_RESIZE_ORDER=linear-first, and the scene reference (the master averaged over each reduced
pixel's footprint, then developed; no sharpening).

  python crops.py <ref-dir> <today.avif> <new.avif> <subject> <out-dir> [x,y ...]

Every crop is 400 x 400 native pixels of the 2546 px copy. One display transform for all of them:
Rec.2020 nits to Rec.709 linear, divided by reference white (203 nits), extended Reinhard on
luminance with white at the export's peak (1000 nits), sRGB coded to 8 bits. Regions: given as
x,y, or found automatically: `glint`, the window holding most reduced pixels whose full-size
footprint has a pixel at display 0.6 or more; `rim`, the window holding most subject pixels within
2 px of an exactly black ground (hairs, legs, edges).
"""
import json
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
from scipy import ndimage

ref_dir = pathlib.Path(sys.argv[1])
today_p, new_p = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
subject, out = sys.argv[4], pathlib.Path(sys.argv[5])
given = [tuple(int(v) for v in a.split(',')) for a in sys.argv[6:]]
out.mkdir(parents=True, exist_ok=True)
meta = json.loads((ref_dir / 'meta.json').read_text())
W, H = meta['width'], meta['height']
S = 400
M1, M2, C1, C2, C3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
TO709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]],
                 np.float32)


def pq_decode(e):
    p = np.power(np.clip(e, 0, 1), 1 / M2)
    return 10000.0 * np.power(np.maximum(p - C1, 0) / (C2 - C3 * p), 1 / M1)


def display(nits):
    lin = np.einsum('ij,hwj->hwi', TO709, nits) / 203.0
    lin = np.maximum(lin, 0)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    lw = 1000.0 / 203.0
    yd = y * (1 + y / (lw * lw)) / (1 + y)
    scale = np.where(y > 1e-9, yd / np.maximum(y, 1e-9), 0)
    v = np.clip(lin * scale[..., None], 0, 1)
    c = np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return np.round(c * 255).astype(np.uint8)


def avif(p):
    a = imagecodecs.avif_decode(p.read_bytes())
    return pq_decode(a[..., :3].astype(np.float32) / 1023.0)


images = {
    'today': avif(today_p),
    'new': avif(new_p),
    'ref': np.fromfile(ref_dir / 'hdr-scene.f32', np.float32).reshape(H, W, 3),
}
fpmax = np.fromfile(ref_dir / 'fp-max.f32', np.float32).reshape(H, W)
ground = fpmax == 0
rim = ~ground & ndimage.binary_dilation(ground, iterations=2)
glint = fpmax >= 0.6


def best(mask):
    ii = np.pad(mask.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    bestv, at = -1, (0, 0)
    for y in range(0, H - S + 1, 20):
        for x in range(0, W - S + 1, 20):
            v = ii[y + S, x + S] - ii[y, x + S] - ii[y + S, x] + ii[y, x]
            if v > bestv:
                bestv, at = v, (x, y)
    return at, int(bestv)


regions = []
if given:
    regions = [(f'r{i}', g, None) for i, g in enumerate(given)]
else:
    at, n = best(glint)
    regions.append(('glint', at, n))
    if ground.any():
        at, n = best(rim)
        regions.append(('rim', at, n))
record = []
for name, (x, y), n in regions:
    for arm, img in images.items():
        crop = display(img[y:y + S, x:x + S])
        p = out / f'd5-ab-{subject}-{name}-r2546-x{x}-y{y}-s{S}-{arm}.png'
        cv2.imwrite(str(p), crop[..., ::-1])
    record.append({'region': name, 'x': x, 'y': y, 'size': S, 'count': n})
    print(subject, name, x, y, n)
(out / f'd5-ab-{subject}.json').write_text(json.dumps(record, indent=1))
