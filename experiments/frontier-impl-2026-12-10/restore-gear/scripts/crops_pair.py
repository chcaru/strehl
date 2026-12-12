"""Lane restore-gear, second subject: native crops of renders of different captures, placed and tone-matched.

  python crops_pair.py <out.png> <px> <y> <x> <tag> [<tag> ...]

Panels left to right, letters A, B, C in each panel's top-left corner and no other text. Each panel is the native
`px` x `px` crop of `out/<tag>/master.tiff` at the reference render's (n1-A's) origin (x, y) moved by that render's
fitted affine field at the crop's centre, rounded to whole pixels (beetle_pair.py's geometry, `tiles-n3/<tag>.geom
.json`; the sub-pixel remainder, at most half a pixel, is left: no resampling), and divided per channel by that
render's exposure scale against the reference (the same file), so every panel is in the 1 s render's units. One
display transform for every panel: the reference panel's own green 99.5th percentile to white, clipped, then the sRGB
curve (gate-windows `crops-gw.py`'s `srgb` and `letter`); 8 px of black between. Origins, shifts, scales and the white
point are written beside the PNG as JSON.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
GW = HERE.parents[1] / 'gate-windows' / 'scripts' / 'crops-gw.py'
_s = importlib.util.spec_from_file_location('cg', GW)
cg = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cg)
SCR = pathlib.Path('C:/strehl-scratch/impl/restore-gear')


def main(out, px, y, x, tags):
    panels = []
    for t in tags:
        gp = SCR / 'tiles-n3' / ('%s.geom.json' % t)
        g = json.loads(gp.read_text()) if gp.exists() else dict(cy=[0, 0, 0], cx=[0, 0, 0], scale=[1, 1, 1])
        p = np.array([1.0, y + px / 2, x + px / 2])
        sy, sx = float(p @ np.array(g['cy'])), float(p @ np.array(g['cx']))
        iy, ix = int(np.round(sy)), int(np.round(sx))
        M = tifffile.memmap(str(SCR / 'out' / t / 'master.tiff'))
        crop = np.asarray(M[y + iy:y + iy + px, x + ix:x + ix + px, :3], np.float32) / np.array(g['scale'], np.float32)
        panels.append(dict(tag=t, crop=crop, shift=[iy, ix], residual=[sy - iy, sx - ix], scale=g['scale']))
    white = float(np.percentile(panels[0]['crop'][..., 1], 99.5))
    n = len(panels)
    img = Image.new('RGB', (n * px + 8 * (n - 1), px), (0, 0, 0))
    for k, p in enumerate(panels):
        im = Image.fromarray((cg.srgb(p['crop'] / white) * 255 + 0.5).astype(np.uint8))
        cg.letter(im, 'ABCDEFGH'[k])
        img.paste(im, (k * (px + 8), 0))
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    meta = dict(origin_x=x, origin_y=y, px=px, white_green_p995_of_A=white, reference='n1-A',
                panels={'ABCDEFGH'[k]: dict(tag=p['tag'], shift_yx=p['shift'], subpixel_left_yx=p['residual'],
                                            scale=p['scale']) for k, p in enumerate(panels)})
    out.with_suffix('.json').write_text(json.dumps(meta, indent=1) + '\n')
    print(json.dumps(meta))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5:])
