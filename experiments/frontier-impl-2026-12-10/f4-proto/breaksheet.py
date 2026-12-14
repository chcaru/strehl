"""Lane f4-proto: the largest breaks the counter finds, as the owner would see them.

  python breaksheet.py <out.png> <zoom> <n> <tag>:<name> [<tag>:<name> ...]

For the n largest breaks (most LOST pixels) over the given crops: a 96 px window centred on the break, two
panels: today's photograph (result.tiff, untouched) and the hair's own front plane per pixel (step1's kr)
through the crop's fitted photograph curve. zoom repeats pixels (named in the file). Prints each window's
master-pixel origin, the break's size, its front and back planes and the curve's residual.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402

outp, zoom, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rows = []
for spec in sys.argv[4:]:
    tag, name = spec.split(':')
    j = json.loads((L.ROOT / 'step1' / ('%s-%s.json' % (tag, name))).read_text())
    for r in j['records']:
        rows.append((r['px'], tag, name, r))
rows.sort(key=lambda t: -t[0])
W = 96
tiles = []
cache = {}
for px, tag, name, r in rows[:n]:
    if (tag, name) not in cache:
        d = L.load(tag, name)
        mp = np.load(L.ROOT / 'step1' / ('%s-%s-maps.npz' % (tag, name)))
        f, resid = L.lut_fit(d['master'], d['result'].astype(np.float64))
        cache[(tag, name)] = (d, f(L.gather(d['P'], mp['kr'])), resid)
    d, front, resid = cache[(tag, name)]
    s = d['master'].shape[0]
    x0 = int(np.clip(r['cx'] - W // 2, 0, s - W))
    y0 = int(np.clip(r['cy'] - W // 2, 0, s - W))
    a = d['result'][y0:y0 + W, x0:x0 + W].astype(np.float64)
    b = front[y0:y0 + W, x0:x0 + W]
    t = np.concatenate([a, np.full((W, 2, 3), 20000.0), b], axis=1)
    tiles.append((t / 257).clip(0, 255).astype(np.uint8))
    bx = d['box']
    print('%s %s break %d px at master (%d, %d); window origin (%d, %d) %d px; front plane %d, back %d; cf %.2f '
          'slope %.2f of s_ref; curve resid %.2f' % (tag, name, px, bx[0] + r['cx'], bx[1] + r['cy'], bx[0] + x0,
                                                       bx[1] + y0, W, r['kr'] + 1, r['jb'] + 1, r['cf'],
                                                       r['slope_rel'], resid))
cols = 4
th, tw = tiles[0].shape[:2]
sheet = np.full((((len(tiles) + cols - 1) // cols) * (th + 6), cols * (tw + 6), 3), 60, np.uint8)
for i, t in enumerate(tiles):
    yy, xx = (i // cols) * (th + 6), (i % cols) * (tw + 6)
    sheet[yy:yy + th, xx:xx + tw] = t
im = Image.fromarray(sheet)
if zoom > 1:
    im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
for i in range(len(tiles)):
    ImageDraw.Draw(im).text((((i % cols) * (tw + 6)) * zoom + 2, ((i // cols) * (th + 6)) * zoom + 2), str(i),
                            fill=(255, 255, 0))
im.save(outp)
print('saved', outp)
