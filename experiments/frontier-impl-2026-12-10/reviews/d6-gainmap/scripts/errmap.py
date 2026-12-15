"""Review of lane d6-gainmap: where the gain-map file's HDR side misses the HDR rendition, and whether an eye could
tell. Reads the lane pipeline's outputs (dev/<tag>/web-hdr-nits.npy, the rendition in Rec.2020 nits, and
out/dec/<file>.hfull.png, libavif's tonemap at the alternate's headroom, 16-bit PQ Rec.2020).

Per pixel: the largest channel's 10-bit PQ error, and deltaE ITP (ITU-R BT.2124; about 1 is a just-noticeable
difference for a still image viewed side by side). Shares by the rendition's luminance, and where the errors sit.
Crops: rendition | candidate | variant, each shown as nits / 1000 in linear BT.709 then sRGB-coded (one transform;
1000 nits is white, so 203 nits is about code 128): headroom differences show as brightness differences.

  python errmap.py <tag> <file> [<file> ...]
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/review-d6')
R2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
Y2020 = np.array([0.2627, 0.6780, 0.0593])


def pq_decode(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_encode(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def ictcp(nits):
    rgb = nits / 10000.0
    m = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    lms = pq_encode(np.maximum(rgb @ m.T, 0) * 10000)
    t = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    return lms @ t.T


def de_itp(a, b):
    x, y = ictcp(a), ictcp(b)
    d = x - y
    return 720 * np.sqrt(d[..., 0] ** 2 + 0.25 * d[..., 1] ** 2 + d[..., 2] ** 2)


def view(nits):
    lin = np.clip((nits / 1000.0) @ R2020_TO_709.T, 0, 1)
    v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(v * 255).astype(np.uint8)


tag = sys.argv[1]
d = S / 'dev' / tag
ref = np.load(d / 'web-hdr-nits.npy').astype(np.float64)
Yr = ref @ Y2020
res = {'tag': tag}
gots = {}
for name in sys.argv[2:]:
    if name.startswith('today-hdr'):   # today's file: its own PQ pixels, no map
        got = pq_decode(imagecodecs.avif_decode((d / 'out' / name).read_bytes()).astype(np.float64) / 1023.0)
    else:
        a = imagecodecs.png_decode((d / 'out' / 'dec' / f'{name}.hfull.png').read_bytes())[..., :3]
        got = pq_decode(a.astype(np.float64) / (65535.0 if a.dtype == np.uint16 else 255.0))
    gots[name] = got
    e = np.abs(pq_encode(got) - pq_encode(ref)).max(-1) * 1023
    de = de_itp(got, ref)
    r = {}
    for lo, hi, lab in ((0, 1, 'under 1 nit'), (1, 203, '1 to 203 nits'), (203, 1e9, 'above 203 nits')):
        m = (Yr >= lo) & (Yr < hi)
        if m.any():
            r[lab] = {'share_px': float(m.mean()), 'pq10_max_channel_err_p50_p99': [float(np.percentile(e[m], 50)), float(np.percentile(e[m], 99))],
                      'dE_ITP_p50_p99': [float(np.percentile(de[m], 50)), float(np.percentile(de[m], 99))],
                      'share_dE_ITP_over_1': float((de[m] > 1).mean()), 'share_dE_ITP_over_4': float((de[m] > 4).mean())}
    big = e > 20
    r['pixels_err_over_20_codes'] = int(big.sum())
    if big.any():
        r['their_ref_lum_nits_p10_p50_p90'] = [float(np.percentile(Yr[big], q)) for q in (10, 50, 90)]
    res[name] = r
    # where is the worst 64 px tile by dE ITP mean (on lit pixels)
    H, W = Yr.shape
    best = (0, 0, 0)
    for y in range(0, H - 63, 32):
        for x in range(0, W - 63, 32):
            v = float((de * (Yr > 100))[y:y + 64, x:x + 64].mean())   # the glints: rendition over 100 nits
            if v > best[0]:
                best = (v, x, y)
    r['worst_64px_tile_dE_ITP_mean_x_y'] = list(best)
print(json.dumps(res, indent=1))
with open(S / 'errmap.jsonl', 'a') as f:
    f.write(json.dumps(res) + '\n')
names = sys.argv[2:]
x, y = res[names[0]]['worst_64px_tile_dE_ITP_mean_x_y'][1:]
x0, y0 = int(min(max(0, x - 168), ref.shape[1] - 400)), int(min(max(0, y - 168), ref.shape[0] - 400))
parts = [view(ref[y0:y0 + 400, x0:x0 + 400])] + [view(gots[n][y0:y0 + 400, x0:x0 + 400]) for n in names]
canvas = np.full((400, 406 * len(parts) - 6, 3), 90, np.uint8)
for i, p in enumerate(parts):
    canvas[:, i * 406:i * 406 + 400] = p
out = S / 'shots' / (f'd6g-hdrdecode-{tag}-x{x0}-y{y0}-s400-rendition-vs-' + '-vs-'.join(n.replace('.avif', '') for n in names) + '-nits-over-1000.png')
out.parent.mkdir(exist_ok=True)
Image.fromarray(canvas).save(out)
print(out)
