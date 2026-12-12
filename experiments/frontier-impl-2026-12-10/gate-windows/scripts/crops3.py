"""Lane gate-windows, round 5 (the owner's choice): three-way side-by-side crops of the linear masters, native pixels.

  python crops3.py <out dir> <px> <name>:<y>:<x>:<A master>,<B master>,<C master> ...

Per place one PNG: panels A, B, C left to right, each the native `px` x `px` crop at top-left (x, y) of its master,
one display transform for all three (A's green 99.5th percentile over the whole master, sampled every 8th pixel, to
white, clipped, then the sRGB curve: `crops-gw.py`'s), 8 px of black between, the letter in each panel's top-left
corner, no other text.
"""
import importlib.util
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

_s = importlib.util.spec_from_file_location('cg', pathlib.Path(__file__).with_name('crops-gw.py'))
cg = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cg)


def main(out_dir, px, specs):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for spec in specs:
        name, y, x, paths = spec.split(':', 3)
        y, x = int(y), int(x)
        masters = paths.split(',')
        A = tifffile.memmap(masters[0])
        s = float(np.percentile(np.asarray(A[::8, ::8, 1], np.float32), 99.5))
        img = Image.new('RGB', (3 * px + 16, px), (0, 0, 0))
        for k, (m, ch) in enumerate(zip(masters, 'ABC')):
            M = tifffile.memmap(m)
            t = np.asarray(M[y:y + px, x:x + px, :3], np.float32) / s
            im = Image.fromarray((cg.srgb(t) * 255 + 0.5).astype(np.uint8))
            cg.letter(im, ch)
            img.paste(im, (k * (px + 8), 0))
        p = out / (name + '.png')
        img.save(p)
        print(p, 'origin (x %d, y %d), %d px, white at %.6g' % (x, y, px, s))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
