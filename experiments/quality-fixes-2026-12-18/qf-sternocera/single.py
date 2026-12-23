"""Single frames of a plane beside the finished master, same place, native size: is a mark the animal's or the program's?

    python single.py OUT.png CAPTURE MASTER.tiff[+MASTER.tiff ...] X,Y SIZE FRAME[:WHITE] ...      X,Y: upright place in the master; frames by number

Each frame is opened from its archive, developed by a plain demosaic (rawpy, linear, no fold, no rebuild), and placed on the master by the
cross-correlation of a 1,600 px neighbourhood. WHITE: the frame's value drawn as white, of 65,535 (default: the crop's 99th percentile).
"""
import importlib.util
import os
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter

os.environ.setdefault('JAV_BASE', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/tmp')
s = importlib.util.spec_from_file_location('look', str(pathlib.Path(__file__).with_name('peek-look.py')))
look = importlib.util.module_from_spec(s)
s.loader.exec_module(look)


def flat(g):
    g = np.log(np.maximum(g, 1e-6) + np.percentile(g, 30))
    g = gaussian_filter(g, 1.5) - gaussian_filter(g, 12)
    return g / g.std()


def main(out, cap, master, xy, size, *frames):
    x, y = map(int, xy.split(','))
    size = int(size)
    m = np.rot90(tifffile.memmap(master.split('+')[0]))
    r = 800
    cy, cx = y + size // 2, x + size // 2
    ref = np.array(m[cy - r:cy + r, cx - r:cx + r])
    w = np.outer(np.hanning(2 * r), np.hanning(2 * r))
    fr = np.fft.fft2(flat(ref[..., 1]) * w)
    draw = lambda c, wh: (np.clip(c / wh, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1')      # noqa: E731
    a = r - size // 2
    c = ref[a:a + size, a:a + size]
    one = np.percentile(c, 99)
    cells = [draw(np.array(np.rot90(tifffile.memmap(q))[y:y + size, x:x + size]), one) for q in master.split('+')]
    for f in frames:
        n, _, white = f.partition(':')
        v = np.rot90(look.opened(pathlib.Path(cap) / ('frame-%06d.ARW.straw' % int(n)), look.rgb).astype(np.float32))
        oy, ox = (v.shape[0] - m.shape[0]) // 2, (v.shape[1] - m.shape[1]) // 2
        b = v[cy - r + oy:cy + r + oy, cx - r + ox:cx + r + ox]
        p = np.fft.ifft2(np.fft.fft2(flat(b[..., 1]) * w) * np.conj(fr)).real
        dy, dx = (int((i + r) % (2 * r) - r) for i in np.unravel_index(np.argmax(p), p.shape))
        yy, xx = y + oy + dy, x + ox + dx
        c = v[yy:yy + size, xx:xx + size]
        wh = float(white) if white else np.percentile(c, 99)
        print(f, 'shift', dx, dy, 'peak/next %.2f' % (p.max() / p.std()), 'white %.0f' % wh, 'clipped share of the crop %.4f' % (c.max(-1) >= 65000).mean(), 'max', c.max((0, 1)))
        cells.append(draw(c, wh))
    pad = [np.pad(q, ((0, 6), (0, 6), (0, 0)), constant_values=128) for q in cells]
    k = 4
    pad += [np.full_like(pad[0], 128)] * (-len(pad) % k)
    Image.fromarray(np.vstack([np.hstack(pad[i:i + k]) for i in range(0, len(pad), k)])).save(out)


main(*sys.argv[1:])
