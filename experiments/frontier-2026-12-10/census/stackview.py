"""Census lane, part 2: look at a registered crop stack (extract.py).

  python stackview.py <name> planes=5,11,25 [x=0 y=0 size=320] [gain=1] [zoom=1] [master=1]

A strip: the master crop (if master=1) then the listed planes, all through the stack's fitted colour matrix and
one display transform (value / tone white x gain -> sRGB), nearest zoom.
"""
import pathlib
import sys

import numpy as np
from PIL import Image

SCR = pathlib.Path('C:/strehl-scratch/frontier/census')
OUT = pathlib.Path('C:/strehl-scratch/frontier/shared/census')


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def show(panels, zoom=1, gap=3):
    """panels: list of float arrays (h, w, 3) already in display-linear 0..1."""
    tiles = []
    for p in panels:
        t = (srgb(p) * 255 + 0.5).astype(np.uint8)
        if zoom > 1:
            t = np.repeat(np.repeat(t, zoom, axis=0), zoom, axis=1)
        tiles.append(t)
        tiles.append(np.full((t.shape[0], gap, 3), 255, np.uint8))
    return np.concatenate(tiles[:-1], axis=1)


if __name__ == '__main__':
    pos = [s for s in sys.argv[1:] if '=' not in s]
    kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
    name = pos[0]
    z = np.load(SCR / 'stacks' / (name + '.npz'))
    planes = z['planes'].tolist()
    want = [int(v) for v in kv['planes'].split(',')]
    x, y, size = int(kv.get('x', 0)), int(kv.get('y', 0)), int(kv.get('size', 320))
    gain, zoom = float(kv.get('gain', 1)), int(kv.get('zoom', 1))
    M = z['colour']
    white = float(z['white'])
    panels = []
    if kv.get('master', '1') == '1':
        panels.append(z['master'][y:y + size, x:x + size] / white * gain)
    for p in want:
        panels.append((z['rgb'][planes.index(p), y:y + size, x:x + size] @ M.T) / white * gain)
    img = show(panels, zoom)
    f = OUT / ('%s-stack-master-planes-%s-x%d-y%d-s%d-gain%g%s.png' % (name, '-'.join(str(p) for p in want), x, y, size, gain, '-x%dview' % zoom if zoom > 1 else ''))
    Image.fromarray(img).save(f)
    print(f)
