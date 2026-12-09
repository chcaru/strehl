"""Review lane, phase 2: how much of the SUBJECT's own dark area does the seeded ground key black?

  python subject_keyed.py <before-dump> <after-dump> <out.json> <label> [<overview png>]

Dumps as ground_probe.py (disp8.u8 of the same master and recipe; before no key, after the robust
seed). Subject outline, independent of the key: the before view's largest channel over code 26 on
an 8x-decimated grid, closed with a 9-cell (72 px) disc, holes filled, then eroded 2 cells (16 px)
so the outline's own rim and the under-black moat are left out. Keyed = the largest channel falls
by >= 1 code. Reported: the outline's share of the frame; keyed pixels inside it (share of the
outline; their before codes p50 / p99 and share >= 3 codes); and keyed-inside components of at
least 32 x 32 px (on the 8x grid: 16 cells), i.e. dark subject areas blacked as a whole.
Overview (optional): the before view at 1/8, x8 gain, keyed-inside pixels in red.
Control (asserted): a synthetic subject (code 100 ring) with a dark interior band (code 3) keyed to
0 reads the band as keyed-inside; ground outside the ring keyed to 0 does not count.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi


def outline(mx):
    s = mx[::8, ::8] > 26
    disc = np.add.outer(np.arange(-9, 10) ** 2, np.arange(-9, 10) ** 2) <= 81
    s = ndi.binary_closing(np.pad(s, 10), structure=disc)[10:-10, 10:-10]
    s = ndi.binary_fill_holes(s)
    return ndi.binary_erosion(s, iterations=2)


def analyse(before, after):
    H, W = before.shape[:2]
    mb, ma = before.max(-1).astype(np.int16), after.max(-1).astype(np.int16)
    keyed = (mb - ma) >= 1
    o8 = outline(mb)
    o = np.kron(o8, np.ones((8, 8), bool))[:H, :W]
    pad = np.zeros((H, W), bool)
    pad[:o.shape[0], :o.shape[1]] = o
    o = pad
    ki = keyed & o
    c = mb[ki]
    lab, n = ndi.label(ki[::8, ::8])
    sizes = np.bincount(lab.ravel())[1:] if n else np.array([], int)
    big = sizes[sizes >= 16]
    rec = {'outline_frac': float(o.mean()), 'keyed_inside_px': int(ki.sum()),
           'keyed_inside_frac_of_outline': float(ki.sum() / max(o.sum(), 1)),
           'keyed_inside_before_code_p50_p99': [float(np.percentile(c, 50)), float(np.percentile(c, 99))] if c.size else None,
           'keyed_inside_before_ge3': float((c >= 3).mean()) if c.size else 0.0,
           'blacked_areas_ge_32px': int(big.size), 'blacked_area_px_largest': int(big.max() * 64) if big.size else 0}
    return rec, ki


H, W = 600, 600
yy, xx = np.mgrid[:H, :W]
r2 = (yy - 300) ** 2 + (xx - 300) ** 2
b = np.full((H, W, 3), 2, np.uint8)
b[r2 < 200 ** 2] = 100
band = (r2 < 200 ** 2) & (np.abs(xx - 300) < 40)
b[band] = 3
a = b.copy()
a[band] = 0
a[r2 >= 200 ** 2] = 0
r, _ = analyse(b, a)
assert r['keyed_inside_px'] >= 0.8 * band.sum() and r['keyed_inside_px'] <= 1.05 * band.sum(), r

bd, ad, out, label = sys.argv[1:5]
m = json.loads((pathlib.Path(ad) / 'meta.json').read_text())
w, h = m['width'], m['height']
before = np.fromfile(pathlib.Path(bd) / 'disp8.u8', np.uint8).reshape(h, w, 3)
after = np.fromfile(pathlib.Path(ad) / 'disp8.u8', np.uint8).reshape(h, w, 3)
rec, ki = analyse(before, after)
rec['label'] = label
if len(sys.argv) > 5:
    from PIL import Image
    v = np.clip(before[::8, ::8].astype(np.int32) * 8, 0, 255).astype(np.uint8)
    v[ki[::8, ::8]] = [255, 0, 0]
    Image.fromarray(v).save(sys.argv[5])
    rec['overview'] = sys.argv[5]
print(json.dumps(rec), flush=True)
p = pathlib.Path(out)
allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = rec
p.write_text(json.dumps(allr, indent=1))
