"""Lane step-gap: side-by-side native crops for the owner.

  python -I sbs.py <analysis.json> <out dir> <k> <n>

For the n structures with the largest worst-phase loss at step multiple k: a SIZE px crop centred on the segment's
centre, A = the dense reference (dense-nr) on the left, B = that structure's worst phase of step k on the right, cut at
B's affine shift (geom/<B>.geom.json) rounded to whole pixels, each divided per channel by its exposure ratio to the
dense render (about 1: one capture). One display transform for both: value / WHITE, clipped, gamma 1/2.2, 8-bit; a 4
px black gap; the letter in the top-left corner of each side; no other text. Origins, sizes and the sub-pixel
remainder in <name>.json.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, 'C:/strehl-scratch/impl/step-gap/scripts')
from thin import geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')
SIZE = 256
WHITE = 0.20


def font(size):
    try:
        return ImageFont.truetype('arialbd.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def main(apath, out_dir, k, n):
    A = json.loads(pathlib.Path(apath).read_text())
    spec = json.loads((SCR / 'look' / 'structures.json').read_text())
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, o in A.items():
        cand = [(t, r) for t, r in o['arms'].items() if t.startswith('k%sp' % k)]
        t, r = max(cand, key=lambda x: x[1]['loss'])
        rows.append((r['loss'], name, t, r))
    rows.sort(reverse=True)
    dense = tifffile.imread(str(SCR / 'out' / 'dense-nr' / 'master.tiff'), maxworkers=4)
    for i, (loss, name, t, r) in enumerate(rows[:int(n)], 1):
        y0, x0, y1, x1 = spec[name]['seg']
        cy, cx = int(round((y0 + y1) / 2)), int(round((x0 + x1) / 2))
        g = geom(t)
        sy, sx = shift_at(g, cy, cx)
        b = tifffile.imread(str(SCR / 'out' / t / 'master.tiff'), maxworkers=4)
        sides, meta = [], dict(structure=name, kind=spec[name]['kind'], over=spec[name]['over'], z=o_z(A, name),
                               loss=loss, left='dense-nr', right=t, d_units=r['d'], size=SIZE, white=WHITE,
                               gamma=2.2, crops={})
        for tag, img, (dy, dx), scale in (('dense-nr', dense, (0, 0), [1, 1, 1]),
                                           (t, b, (int(round(sy)), int(round(sx))), g['scale'])):
            oy, ox = cy - SIZE // 2 + dy, cx - SIZE // 2 + dx
            c = img[oy:oy + SIZE, ox:ox + SIZE, :3].astype(np.float32) / np.array(scale, np.float32)
            v = (np.clip(c / WHITE, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)
            im = Image.fromarray(v)
            ImageDraw.Draw(im).text((6, 2), 'A' if tag == 'dense-nr' else 'B', fill=(255, 255, 255), font=font(28),
                                    stroke_width=3, stroke_fill=(0, 0, 0))
            sides.append(np.asarray(im))
            meta['crops'][tag] = dict(origin_yx=[oy, ox], size=SIZE, scale=scale,
                                      subpixel_left=[sy - dy, sx - dx] if tag != 'dense-nr' else [0, 0])
        del b
        Image.fromarray(np.concatenate([sides[0], np.zeros((SIZE, 4, 3), np.uint8), sides[1]], 1)).save(
            out_dir / ('%d-%s.png' % (i, name)))
        (out_dir / ('%d-%s.json' % (i, name))).write_text(json.dumps(meta, indent=1) + '\n')
        print(i, name, t, 'loss %.3f d %.0f' % (loss, r['d']), meta['crops'])


def o_z(A, name):
    return A[name]['z']


if __name__ == '__main__':
    main(*sys.argv[1:5])
