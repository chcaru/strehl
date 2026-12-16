"""Lane relief: Web-size pixels at code 0 today that Relief lights. Are they ground, or the subject's own edge?

A Web pixel's value reads full-size pixels within the resize kernel and the sharpening (Mitchell, support 2 output
px, then sharpening at 0.8 px: about 3 output px, 11 full-size px at 3.73 full px a Web px). It is ground at the Web
size only when no subject pixel (today's light over 1e-3 at full size) lies within that reach.
  python webground.py <tag> [strength]
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

SCR = pathlib.Path('C:/strehl-scratch/impl/relief')
tag = sys.argv[1]
s = sys.argv[2] if len(sys.argv) > 2 else '1.00'
M = SCR / 'm' / tag
rep = json.loads((M / 'report-0.00.json').read_text())
W, H = rep['size_full']
WW, WH = rep['size_web']


def u16(name, w, h):
    return np.fromfile(M / name, np.uint16).reshape(h, w, 3)


def light(a):
    v = a.astype(np.float32) / 65535
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return v @ np.array([0.2126, 0.7152, 0.0722], np.float32)


matte = light(u16('sdr-full-0.00.u16', W, H)) > 1e-3
scale = W / WW
# Subject within reach of each Web pixel: max-pool of the matte over the pixel's footprint grown by the reach.
reach = int(sys.argv[3]) if len(sys.argv) > 3 else 11
grown = ndi.maximum_filter(matte, size=2 * reach + 1)
cy = np.clip(((np.arange(WH) + 0.5) * scale).astype(int), 0, H - 1)
cx = np.clip(((np.arange(WW) + 0.5) * scale).astype(int), 0, W - 1)
near_subject = grown[np.ix_(cy, cx)]
z0 = (((u16('sdr-web-0.00.u16', WW, WH).astype(np.uint32) + 128) // 257) == 0).all(-1)
on8 = (u16(f'sdr-web-{s}.u16', WW, WH).astype(np.uint32) + 128) // 257
z1 = (on8 == 0).all(-1)
lit = z0 & ~z1
h0 = np.fromfile(M / 'hdr-web-0.00.f32', np.float32).reshape(WH, WW, 3)
h1 = np.fromfile(M / f'hdr-web-{s}.f32', np.float32).reshape(WH, WW, 3)
hz0, hz1 = (h0 == 0).all(-1), (h1 == 0).all(-1)
hlit = hz0 & ~hz1
ground = ~near_subject
res = {'tag': tag, 'strength': s, 'reach_full_px': reach,
       'web_ground_px': int(ground.sum()),
       'sdr_ground_code0_off': int((z0 & ground).sum()), 'sdr_ground_code0_on': int((z1 & ground).sum()),
       'sdr_off_zero_now_lit': int(lit.sum()), 'sdr_of_them_on_ground': int((lit & ground).sum()),
       'sdr_of_them_max_code': int(on8[lit].max()) if lit.any() else 0,
       'hdr_ground_zero_off': int((hz0 & ground).sum()), 'hdr_ground_zero_on': int((hz1 & ground).sum()),
       'hdr_off_zero_now_lit': int(hlit.sum()), 'hdr_of_them_on_ground': int((hlit & ground).sum()),
       'ground_pixels_changed_sdr': int((ground & (on8 != (u16('sdr-web-0.00.u16', WW, WH).astype(np.uint32) + 128) // 257).any(-1)).sum()),
       'ground_pixels_changed_hdr': int((ground & (h1 != h0).any(-1)).sum())}
print(json.dumps(res, indent=1))
(SCR / 'results' / f'webground-{tag}-{s}.json').write_text(json.dumps(res, indent=1))
