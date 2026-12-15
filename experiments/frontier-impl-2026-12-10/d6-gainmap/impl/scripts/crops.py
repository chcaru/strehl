"""Lane d6-gainmap: pictures for the record, native, 400 px panels, 6 px gaps, origins in the names.

1. From the headless Edge shots (shots/<tag>-<region>-x..-y..-s400.png, panels: SDR rendition PNG, plain SDR
   AVIF, today's HDR Web file, gain-map AVIF): SDR rendition | today's HDR Web file | gain-map AVIF.
2. The HDR side, one transform for all (nits / 1000 in linear BT.709, then sRGB-coded; 1000 nits is white):
   the HDR rendition | today's HDR file decoded | the gain-map file with the map applied by libavif, at the
   scarab's glint window, and at a window of its keyed ground beside the subject with a gain of 64 (named) so a
   lift would show.
"""
import json
import pathlib

import imagecodecs
import numpy as np
from PIL import Image, ImageDraw

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
OUT = S / 'pictures'
OUT.mkdir(exist_ok=True)
R2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def panel(parts, labels, name):
    c = Image.new('RGB', (len(parts) * 406 - 6, 416), (90, 90, 90))
    d = ImageDraw.Draw(c)
    for k, (p, lab) in enumerate(zip(parts, labels)):
        c.paste(Image.fromarray(np.ascontiguousarray(p)), (k * 406, 0))
        d.text((k * 406 + 2, 402), lab, fill=(255, 255, 0))
    c.save(OUT / name)
    print(OUT / name)


def pq_decode(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def view(nits, gain=1.0):
    lin = np.clip((nits * gain / 1000.0) @ R2020_TO_709.T, 0, 1)
    v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(v * 255).astype(np.uint8)


picks = json.loads((S / 'results' / 'edge-picks.json').read_text())
for tag, regions in picks.items():
    for region, (x, y) in regions.items():
        shot = S / 'shots' / f'{tag}-{region}-x{x}-y{y}-s400.png'
        a = np.asarray(Image.open(shot).convert('RGB'))
        parts = [a[:, i * 406:i * 406 + 400] for i in (0, 2, 3)]
        panel(parts, ['SDR rendition', "today's HDR Web file", 'gain-map AVIF'],
              f'd6g-impl-edge159-{tag}-{region}-x{x}-y{y}-s400-sdr-vs-today-vs-gainmap.png')

tag = 'scarab'
d = S / 'web' / tag
info = json.loads((d / 'report.json').read_text())
w, h = info['renditions']['width'], info['renditions']['height']
ref = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
today = pq_decode(imagecodecs.avif_decode((d / 'web-hdr.avif').read_bytes()).astype(np.float64) / 1023.0)
gm = pq_decode(imagecodecs.png_decode((d / 'dec-hfull.png').read_bytes())[..., :3].astype(np.float64) / 65535.0)
x, y = picks[tag]['glints']
panel([view(v[y:y + 400, x:x + 400]) for v in (ref, today, gm)],
      ['HDR rendition', "today's HDR file", 'gain-map file, map applied'],
      f'd6g-impl-hdrside-{tag}-x{x}-y{y}-s400-rendition-vs-today-vs-gainmap-nits-over-1000.png')
# the ground beside the subject: the 400 px window with the most ground pixels next to lit ones
ground = (ref == 0).all(-1)
best = None
for yy in range(0, h - 400, 50):
    for xx in range(0, w - 400, 50):
        g = ground[yy:yy + 400, xx:xx + 400].mean()
        if 0.4 < g < 0.7 and (best is None or abs(g - 0.55) < best[0]):
            best = (abs(g - 0.55), xx, yy)
_, x, y = best
panel([view(v[y:y + 400, x:x + 400], 64.0) for v in (ref, today, gm)],
      ['HDR rendition x64', "today's HDR file x64", 'gain-map file x64'],
      f'd6g-impl-hdrside-{tag}-ground-x{x}-y{y}-s400-rendition-vs-today-vs-gainmap-nits-over-1000-gain64.png')
