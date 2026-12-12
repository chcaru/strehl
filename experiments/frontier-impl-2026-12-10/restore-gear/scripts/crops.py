"""Lane restore-gear: side-by-side native crops of linear masters (gate-windows' crops3.py, any number of panels).

  python crops.py <out.png> <px> <y> <x> <master> [<master> ...]

Panels left to right, letters A, B, C, ... in each panel's top-left corner and no other text; each the native `px` x
`px` crop at top-left (x, y) of its master (renders of one capture share the frame, so one origin serves all); one
display transform for every panel: the first master's green 99.5th percentile (whole master, every 8th pixel) to
white, clipped, then the sRGB curve (gate-windows `crops-gw.py`'s `srgb` and `letter`); 8 px of black between. The
origin, size and white point are printed and written beside the PNG as JSON.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

GW = pathlib.Path(__file__).resolve().parents[2] / 'gate-windows' / 'scripts' / 'crops-gw.py'
_s = importlib.util.spec_from_file_location('cg', GW)
cg = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cg)


def main(out, px, y, x, masters):
    A = tifffile.memmap(masters[0])
    s = float(np.percentile(np.asarray(A[::8, ::8, 1], np.float32), 99.5))
    n = len(masters)
    img = Image.new('RGB', (n * px + 8 * (n - 1), px), (0, 0, 0))
    for k, m in enumerate(masters):
        M = tifffile.memmap(m)
        t = np.asarray(M[y:y + px, x:x + px, :3], np.float32) / s
        im = Image.fromarray((cg.srgb(t) * 255 + 0.5).astype(np.uint8))
        cg.letter(im, 'ABCDEFGH'[k])
        img.paste(im, (k * (px + 8), 0))
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    meta = dict(origin_x=x, origin_y=y, px=px, white=s, panels={'ABCDEFGH'[k]: m for k, m in enumerate(masters)})
    out.with_suffix('.json').write_text(json.dumps(meta, indent=1) + '\n')
    print(out, meta)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5:])
