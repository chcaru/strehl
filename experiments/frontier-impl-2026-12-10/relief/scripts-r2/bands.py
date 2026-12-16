"""Lane relief, round 2: the change Relief makes by distance inside the silhouette, round 1 against this build.

The outer ground is today's light at or under 1e-3 connected to the frame's border (holes in the body are not
ground). For bands of distance inside (full-size px), the median change in stops (display light, Relief 1.00 over
today) for round 1 (r2/m1), this build with round 1's hold (r2/m-half) and this build (r2/m). A band whose change
falls well below the bands inside it is a dark rim beside the silhouette.

  python bands.py <tag>
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import rr

tag = sys.argv[1]
W, H = rr.sizes(tag)['full']
S = rr.SCR


def light(folder, s):
    return rr.light16(np.memmap(S / folder / tag / f'sdr-full-{s}.u16', np.uint16, 'r', shape=(H, W, 3)))


L0 = light('m', '0.00')
matte = L0 > 1e-3
glab, _ = ndi.label(~matte)
border = np.unique(np.concatenate([glab[0], glab[-1], glab[:, 0], glab[:, -1]]))
outer = np.isin(glab, border[border > 0])
del glab
din = ndi.distance_transform_edt(~outer).astype(np.float32)
edges = [0, 4, 8, 16, 32, 64, 128, 256, 100000]
res = {'tag': tag, 'bands_px': edges}
for name, folder in (('r1', 'm1'), ('half', 'm-half'), ('r2', 'm')):
    ch = np.log2(np.maximum(light(folder, '1.00'), 1e-6) / np.maximum(L0, 1e-6))
    rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        sel = matte & (din > a) & (din <= b)
        rows.append([a, b, int(sel.sum()), round(float(np.median(ch[sel])), 3) if sel.any() else None])
    res[name] = rows
    del ch
print(json.dumps(res, indent=1))
(rr.RES / f'bands-{tag}.json').write_text(json.dumps(res, indent=1))
