"""qf-review-depthwin, the veil prototype's review: a contact sheet of native crops, today | arm | witness (optional),
one row per component, to classify each by eye.

    python -I vssheet.py <out.png> <today master> <arm master> <witness master>@dx,dy|- <size> <zoom> x0,x1,y0,y1 [...]

Each crop is centred on the component's box, <size> native px square, nearest-neighbour zoom. One transform per row
(linear to that row's white = today's 99.7th percentile in the crop, then sRGB), the same for every panel in the row.
The component's box is outlined in red on the arm's panel only (on a copy: the outline never touches the today
panel). A row label is drawn as a small white index in the left margin (1, 2, ...); the index order is the
argument order. Witness '-' leaves that panel out.
"""
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def crop(path, x0, y0, s, dx=0, dy=0):
    m = tifffile.memmap(path, mode='r')
    h, w = m.shape[:2]
    ya, xa = y0 + dy, x0 + dx
    out = np.zeros((s, s, 3), np.float32)
    ys, xs = max(ya, 0), max(xa, 0)
    ye, xe = min(ya + s, h), min(xa + s, w)
    out[ys - ya:ye - ya, xs - xa:xe - xa] = m[ys:ye, xs:xe, :3]
    return out


def show(a, white):
    x = np.clip(a / white, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return (x * 255 + 0.5).astype(np.uint8)


outp, tp, ap, wspec, s, z = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
wit = None
if wspec != '-':
    wp, sh = wspec.rsplit('@', 1)
    wdx, wdy = (int(v) for v in sh.split(','))
    wit = (wp, wdx, wdy)
rows = []
for i, box in enumerate(sys.argv[7:]):
    x0, x1, y0, y1 = (int(v) for v in box.split(','))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    ox, oy = cx - s // 2, cy - s // 2
    t = crop(tp, ox, oy, s)
    a = crop(ap, ox, oy, s)
    white = max(float(np.percentile(t @ LUMA, float(__import__("os").environ.get("VS_WHITE_PCT", "99.7")))), 1e-4)
    panels = [show(t, white), show(a, white)]
    if wit:
        panels.append(show(crop(wit[0], ox, oy, s, wit[1], wit[2]), white))
    ims = [Image.fromarray(p).resize((s * z, s * z), Image.NEAREST) for p in panels]
    d = ImageDraw.Draw(ims[1])
    d.rectangle([(x0 - ox) * z - 1, (y0 - oy) * z - 1, (x1 - ox + 1) * z, (y1 - oy + 1) * z], outline=(255, 0, 0))
    row = Image.new('RGB', (len(ims) * (s * z + 6) + 30, s * z + 6), (255, 255, 255))
    ImageDraw.Draw(row).text((4, 4), str(i + 1), fill=(0, 0, 0))
    for j, im in enumerate(ims):
        row.paste(im, (30 + j * (s * z + 6), 3))
    rows.append(row)
sheet = Image.new('RGB', (rows[0].width, sum(r.height for r in rows)), (255, 255, 255))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height
sheet.save(outp)
print('wrote', outp, sheet.size)
