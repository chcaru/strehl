"""Where are the bright pixels the ground key blackens (membership 1)?

  python keyed_holes.py <master.tiff> <keyed.u8> <key-on fix tiff> <out.json>

For each bright keyed pixel (master largest channel > 5 % of white, keyed == 1): its master value and luminance,
the share of bright pixels and of keyed pixels in its 33 x 33 and 101 x 101 neighbourhoods, the size of its own
bright cluster (8-connected bright pixels), the size of the keyed component it lies in (4-connected keyed), and
whether that component is the frame's largest keyed component (the ground proper)."""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

mp, kp, onp, outp = sys.argv[1:5]
with tifffile.TiffFile(mp) as t:
    desc = t.pages[0].description or ''
white = float(re.search(r'"white"\s*:\s*([0-9.eE+-]+)', desc).group(1))
m = tifffile.memmap(mp, mode='r')
H, W = m.shape[:2]
keyed = np.fromfile(kp, np.uint8).reshape(H, W) == 1
mx = np.empty((H, W), np.float32)
Y = np.empty((H, W), np.float32)
for ys in range(0, H, 512):
    c = np.asarray(m[ys:ys + 512, :, :3], np.float32)
    mx[ys:ys + 512] = c.max(axis=2)
    Y[ys:ys + 512] = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
bright = mx > 0.05 * white
kb = bright & keyed
yy, xx = np.nonzero(kb)
print('white', white, 'bright keyed', kb.sum(), 'of which Y<=0', int((kb & (Y <= 0)).sum()))
lab, n = ndimage.label(keyed)  # 4-connected
sizes = np.bincount(lab.ravel())
sizes[0] = 0
big = int(sizes.argmax())
blab, bn = ndimage.label(bright, structure=np.ones((3, 3)))
bsizes = np.bincount(blab.ravel())
# neighbourhood shares via box filters
def share(mask, r):
    return ndimage.uniform_filter(mask.astype(np.float32), size=2 * r + 1, mode='constant')
sb16, sk16, sb50, sk50 = share(bright, 16), share(keyed, 16), share(bright, 50), share(keyed, 50)
rows = []
for y, x in zip(yy, xx):
    rows.append({
        'x': int(x), 'y': int(y), 'master': [round(float(v), 4) for v in m[y, x, :3]], 'Y': round(float(Y[y, x]), 5),
        'bright33': round(float(sb16[y, x]), 3), 'keyed33': round(float(sk16[y, x]), 3),
        'bright101': round(float(sb50[y, x]), 3), 'keyed101': round(float(sk50[y, x]), 3),
        'cluster': int(bsizes[blab[y, x]]), 'keyed_comp': int(sizes[lab[y, x]]), 'in_largest': bool(lab[y, x] == big),
    })
on = tifffile.memmap(onp, mode='r')
summary = {
    'white': white, 'bright_keyed': len(rows), 'nonpos_luma': int(sum(r['Y'] <= 0 for r in rows)),
    'keyed_components': int(n), 'largest_keyed_component': int(sizes[big]),
    'in_largest_component': int(sum(r['in_largest'] for r in rows)),
    'bright33_median': float(np.median([r['bright33'] for r in rows])) if rows else None,
    'bright101_median': float(np.median([r['bright101'] for r in rows])) if rows else None,
    'keyed33_median': float(np.median([r['keyed33'] for r in rows])) if rows else None,
    'cluster_sizes_hist': np.histogram([r['cluster'] for r in rows], [1, 2, 3, 5, 9, 17, 33, 65, 129, 1e9])[0].tolist(),
    'bright33_hist': np.histogram([r['bright33'] for r in rows], [0, 0.01, 0.05, 0.1, 0.2, 0.5, 1.01])[0].tolist(),
}
print(json.dumps(summary))
# Bounding box and densest 400 px window
if rows:
    acc = np.zeros((H // 50 + 1, W // 50 + 1), int)
    for r in rows:
        acc[r['y'] // 50, r['x'] // 50] += 1
    by, bx = np.unravel_index(acc.argmax(), acc.shape)
    summary['densest_50px_cell'] = [int(bx * 50), int(by * 50), int(acc.max())]
    print('densest 50 px cell', summary['densest_50px_cell'])
json.dump({'summary': summary, 'rows': rows}, open(outp, 'w'))
