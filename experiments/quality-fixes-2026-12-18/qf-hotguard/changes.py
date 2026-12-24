"""What a change of the correction does to a finished linear master, over the whole frame.

    python changes.py A.tiff B.tiff OUT.json [CROPDIR NAME]

Counts the pixels that differ at all, and by more than 1, 5 and 20 % of the 9 px mean of the brightest channel in A (and by more than 0.0005 of
the range, so that black ground does not count its own rounding). Joins the ones over 5 % to places and lists the largest, by the light they
move. With CROPDIR, both masters round the ten largest are saved as PNG, 100 px square, three times enlarged without smoothing, one display
transform for both: linear times a gain that puts the 99.5 % point of A's crop at white, then sRGB."""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

a, b = (np.array(tifffile.memmap(f))[..., :3].astype(np.float32) for f in sys.argv[1:3])
if tifffile.TiffFile(sys.argv[1]).pages[0].dtype.kind == 'u':
    a, b = a / 65535, b / 65535
d = np.abs(b - a).max(-1)
s = np.maximum(nd.uniform_filter(a.max(-1), 9), 1e-5)
r = dict(pixels=d.size, differ=int((d > 0).sum()))
for t in (.01, .05, .2):
    r['over %g %%' % (100 * t)] = int(((d > t * s) & (d > 5e-4)).sum())
faint = (d > .2 * s) & (d > 5e-5) & (d <= 5e-4)      # on black ground: under the count above, for the eye that lifts it
r['faint, over 20 % and over 0.00005'] = int(faint.sum())
r['faint examples'] = [[int(x), int(y), float(d[y, x].round(6)), float(s[y, x].round(6)), [float(v.round(6)) for v in a[y, x]], [float(v.round(6)) for v in b[y, x]]] for y, x in np.argwhere(faint)[:: max(1, int(faint.sum()) // 8)][:8]]
lab, n = nd.label(nd.binary_dilation((d > .05 * s) & (d > 5e-4), iterations=6))
r['places over 5 %'] = n
box = nd.find_objects(lab)
top = sorted(((float(d[k].max()), float((d / s)[k].max()), k[1].start, k[0].start, k[1].stop - k[1].start, k[0].stop - k[0].start) for k in box), reverse=True)[:40]
r['largest'] = [dict(change=round(v[0], 5), of_level=round(v[1], 3), x=v[2], y=v[3], w=v[4], h=v[5]) for v in top]
print(json.dumps({k: v for k, v in r.items() if k != 'largest'}))
for v in r['largest'][:12]:
    print(v)
json.dump(r, open(sys.argv[3], 'w'), indent=1)
if len(sys.argv) > 4:
    from PIL import Image
    out = pathlib.Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    H, W = d.shape
    for i, v in enumerate(r['largest'][:10]):
        y, x = min(max(v['y'] + v['h'] // 2 - 50, 0), H - 100), min(max(v['x'] + v['w'] // 2 - 50, 0), W - 100)
        g = 1 / max(np.percentile(a[y:y + 100, x:x + 100].max(-1), 99.5), 1e-4)
        t = []
        for m in (a, b):
            c = np.clip(m[y:y + 100, x:x + 100] * g, 0, 1)
            c = np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)
            t.append(np.kron((c * 255 + .5).astype(np.uint8), np.ones((3, 3, 1), np.uint8)))
        Image.fromarray(np.concatenate([t[0], np.full((300, 6, 3), 128, np.uint8), t[1]], 1)).save(out / ('%s-%02d-%d-%d-x%.0f.png' % (sys.argv[5], i, x, y, g)))
