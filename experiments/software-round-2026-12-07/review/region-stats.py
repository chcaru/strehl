# python region-stats.py <off master> <on master> <glint dump prefix> [name=x,y,w,h ...]
"""Where the glint layer changes the picture, by mask class, on green (linear masters):
core (mask >= 0.99), ring (0 < mask < 0.99), outside (mask == 0, must be identical).
Per class: share of the region, mean level on/off, fine-band energy on/off (DoG 0.7 - 1.6 px of
green, squared, mean) and the 'detail' figure of the specular plan's GS5 gate (top quartile of
16 px block mean |Laplacian| of green capped at 0.5, over the whole region). Without regions, the
whole frame in 1024-row strips (energies over the full frame)."""
import json, sys
import numpy as np, tifffile
from scipy import ndimage

A = tifffile.memmap(sys.argv[1]); B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
H, W = A.shape[:2]
regions = [s.split('=') for s in sys.argv[4:]] or [['frame', f'0,0,{W},{H}']]
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def blocks(a, b):
    h, w = a.shape[0] // b * b, a.shape[1] // b * b
    return a[:h, :w].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(-1, b, b)


out = {}
for name, xywh in regions:
    x, y, w, h = (int(v) for v in xywh.split(','))
    acc = {c: dict(n=0, la=0.0, lb=0.0, ea=0.0, eb=0.0) for c in ('core', 'ring', 'outside')}
    det = []
    for y0 in range(y, y + h, 1024):
        y1 = min(y + h, y0 + 1024)
        pad = 8
        ya, yb = max(0, y0 - pad), min(H, y1 + pad)
        a = np.asarray(A[ya:yb, x:x + w, 1]).astype(np.float64)
        b = np.asarray(B[ya:yb, x:x + w, 1]).astype(np.float64)
        ba, bb = band(a)[y0 - ya:y0 - ya + (y1 - y0)], band(b)[y0 - ya:y0 - ya + (y1 - y0)]
        a, b = a[y0 - ya:y0 - ya + (y1 - y0)], b[y0 - ya:y0 - ya + (y1 - y0)]
        m = np.repeat(np.repeat(mask[y0 // 2:(y1 + 1) // 2 + 1, x // 2:(x + w) // 2 + 1], 2, 0), 2, 1)
        m = m[y0 % 2:y0 % 2 + (y1 - y0), x % 2:x % 2 + w]
        cls = {'core': m >= 0.99, 'ring': (m > 0) & (m < 0.99), 'outside': m <= 0}
        for c, sel in cls.items():
            d = acc[c]
            d['n'] += int(sel.sum()); d['la'] += float(a[sel].sum()); d['lb'] += float(b[sel].sum())
            d['ea'] += float((ba[sel] ** 2).sum()); d['eb'] += float((bb[sel] ** 2).sum())
        if (y1 - y0) >= 16:
            la = np.abs(ndimage.laplace(np.minimum(a, 0.5))); lb = np.abs(ndimage.laplace(np.minimum(b, 0.5)))
            det.append((blocks(la, 16).mean(axis=(1, 2)), blocks(lb, 16).mean(axis=(1, 2))))
    r = {}
    tot = sum(d['n'] for d in acc.values())
    for c, d in acc.items():
        if d['n']:
            r[c] = {'share': d['n'] / tot, 'level_on_over_off': d['lb'] / d['la'] if d['la'] else None,
                    'fine_energy_on_over_off': d['eb'] / d['ea'] if d['ea'] else None}
    da = np.concatenate([p[0] for p in det]); db = np.concatenate([p[1] for p in det])
    q = lambda v: float(np.mean(np.sort(v)[-len(v) // 4:]))
    r['gs5_detail_on_over_off'] = q(db) / q(da)
    out[name] = r
print(json.dumps(out, indent=1))
