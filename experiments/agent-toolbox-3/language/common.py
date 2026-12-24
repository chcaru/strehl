"""Where the owner's masters lie (read only), and how a picture is written."""
import sys, tifffile
import numpy as np
from PIL import Image
from look import *

EXE = 'G:/strehl-work/tb3-language/target/release/look-session.exe'
SCRATCH = 'G:/strehl-work/tb3-language'
R = 'C:/strehl-scratch/impl/'
MASTERS = {'jewel': R + 'qf-sternocera/stage-c/out/A/master.tiff', 'weevil': R + 'restack/glitter-weevil/master.tiff',
           'scarab': R + 'restack/green-scarab/master.tiff', 'gold': R + 'restack/green-gold-scarab/master.tiff', 'dragonfly': R + 'restack/dragonfly/master.tiff'}

def open_subject(s, n, keep=False):
    s.open(n, MASTERS[n], levels=7, keep=keep)
    if n == 'jewel':
        # The depth file any device render can write today: focus, and the sharpest plane's evidence.
        for k, page in zip(('deep', 'sharp'), tifffile.TiffFile(MASTERS[n].replace('master.tiff', 'result.depth.tif')).pages):
            page.asarray().astype(np.float32).tofile(SCRATCH + '/f.raw')
            s.fields.add(f'{n}.{k}')
            s.ask(cmd='field', name=f'{n}.{k}', path=SCRATCH + '/f.raw', w=9504, h=6336, level=4)

def code8(v): return (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)
def save(v, path, **k): Image.fromarray(code8(v) if v.dtype != np.uint8 else v).save(path, **k)
def row(*a, gap=8, axis=1):
    pad = [np.ones_like(a[0][:gap] if axis == 0 else a[0][:, :gap])]
    out = []
    for v in a: out += [v] + pad
    return np.concatenate(out[:-1], axis)
def tiles(s, look, n, rect, zoom=0, side=1536, **k):
    """A large rectangle, a tile at a time. Tiles meet without a seam, since each reads its own surroundings."""
    x0, y0, x1, y1 = rect
    out = None
    for y in range(y0, y1, side):
        for x in range(x0, x1, side):
            r = [x, y, min(x + side, x1), min(y + side, y1)]
            v = s.run(look, n, rect=r, zoom=zoom, **k)
            if out is None: out = np.empty((y1 - y0, x1 - x0, v.shape[2]), np.float32)
            out[r[1] - y0:r[3] - y0, r[0] - x0:r[2] - x0] = v
    return out
