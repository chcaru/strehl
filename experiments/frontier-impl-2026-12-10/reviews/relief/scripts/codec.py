"""Review of lane relief, point 2 in the files themselves: decoded exports, today against Relief.

Files from relief-exports (the desktop's export path) at strength 0 and S, `STREHL_GAIN_MAP=on`. Decoded with
imagecodecs (AVIF: the primary image, which for the gain-map file is its SDR base; JPEG). Ground is as in
ground.py: by footprint at the Web size; at full size, pixels farther than 1 px from today's subject.

  python codec.py <tag> <dir_off> <dir_on> <label>
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from scipy import ndimage as ndi

import rr

tag, d0, d1, label = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4]
sz = rr.sizes(tag)
W, H = sz['full']
L0 = rr.light16(rr.u16(tag, 'sdr-full-0.00.u16', (W, H)))
matte = L0 > 1e-3
del L0
dist = ndi.distance_transform_edt(~matte).astype(np.float32)
res = {'tag': tag, 'label': label}


def decode(p):
    b = p.read_bytes()
    if p.suffix == '.avif':
        return imagecodecs.avif_decode(b)
    return imagecodecs.jpeg8_decode(b) if p.suffix == '.jpg' else None


def web_ground(ww, wh):
    sx, sy = W / ww, H / wh
    ii = np.zeros((H + 1, W + 1), np.int64)
    ii[1:, 1:] = np.cumsum(np.cumsum(matte, 0, dtype=np.int64), 1)
    u, v = np.arange(ww), np.arange(wh)
    x0 = np.clip(np.floor(u * sx).astype(int) - 1, 0, W)
    x1 = np.clip(np.ceil((u + 1) * sx).astype(int) + 1, 0, W)
    y0 = np.clip(np.floor(v * sy).astype(int) - 1, 0, H)
    y1 = np.clip(np.ceil((v + 1) * sy).astype(int) + 1, 0, H)
    foot = ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)] - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)]
    cy = np.clip(((v + 0.5) * sy).astype(int), 0, H - 1)
    cx = np.clip(((u + 0.5) * sx).astype(int), 0, W - 1)
    return foot == 0, dist[np.ix_(cy, cx)]


for name in ('web-hdr.avif', 'web-gainmap.avif', 'export.jpg', 'export-hdr.avif', 'export-gainmap.avif'):
    p0, p1 = d0 / name, d1 / name
    if not (p0.exists() and p1.exists()):
        continue
    a0, a1 = decode(p0), decode(p1)
    h, w = a0.shape[:2]
    if (w, h) == (W, H):
        ground, dd = dist > 1, dist
    else:
        ground, dd = web_ground(w, h)
    z0 = (a0 == 0).all(-1)
    lit = z0 & (a1 > 0).any(-1)
    gl = lit & ground
    ch = ground & (a1 != a0).any(-1)
    r = {'size': [w, h], 'dtype': str(a0.dtype), 'max_code': int(a0.max()),
         'ground_px': int(ground.sum()), 'ground_zero_today': int((z0 & ground).sum()),
         'ground_zero_with_relief': int(((a1 == 0).all(-1) & ground).sum()),
         'zero_today_lit': int(lit.sum()), 'zero_today_lit_on_ground': int(gl.sum()),
         'lit_on_ground_max_code': int(a1[gl].max()) if gl.any() else 0,
         'lit_on_ground_distance_p50_max': [float(np.median(dd[gl])), float(dd[gl].max())] if gl.any() else [],
         'lit_on_ground_beyond_18px': int((gl & (dd > 18)).sum()),
         'ground_changed': int(ch.sum()), 'ground_changed_beyond_18px': int((ch & (dd > 18)).sum()),
         'ground_changed_beyond_64px': int((ch & (dd > 64)).sum()),
         'ground_max_abs_change': int(np.abs(a1.astype(int) - a0.astype(int))[ground].max())}
    # Today's own codec spill: ground pixels lit today within the same band, for scale.
    r['ground_lit_today'] = int((ground & ~z0).sum())
    res[name] = r
    print(name, json.dumps(r), flush=True)
(rr.RES / f'codec-{tag}-{label}.json').write_text(json.dumps(res, indent=1))
