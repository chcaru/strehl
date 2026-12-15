"""Lane site-sdr round 2: the worst place for a halo on the black ground, enlarged.

For a photograph and size: in the 3-pixel band of ground beside the subject (as measure_resize2.py),
the pixel where the linear-bicubic size has its largest code; a 100 px window around it from the area
reference, round 1 and linear bicubic, each enlarged 4 times by repeating pixels (no resampling), with
the codes multiplied by 4 to show near-black. Native pixels; the same display transform for all three.

  python halo_zoom.py <tag> <size>
"""
import sys

import imagecodecs
import numpy as np
import scipy.ndimage as ndi
from PIL import Image

import measure_resize2 as m

tag, size = sys.argv[1], sys.argv[2]
code = imagecodecs.avif_decode((m.S / 'dev' / tag / 'sdr.avif').read_bytes())[..., :3]
full = m.dec(code.astype(np.float32) / (1023.0 if code.dtype == np.uint16 else 255.0))
lin, off = m.tier('lin', tag, size)[0], m.tier('off', tag, size)[0]
h, w = lin.shape[:2]
blk = np.asarray(Image.fromarray((full.max(axis=2) == 0).astype(np.float32), 'F').resize((w, h), Image.BOX)) >= 0.9999
band = blk & ~ndi.binary_erosion(blk, iterations=3)
y, x = np.unravel_index(np.argmax(np.where(band, lin.max(-1).astype(np.int32), -1)), band.shape)
ref = np.round(m.enc(m.area(full, (w, h))) * 255).astype(np.uint8)
x0, y0 = max(0, min(x - 50, w - 100)), max(0, min(y - 50, h - 100))
parts = []
for a in (ref, off[:, :w] if off.shape[1] >= w else off, lin):
    a = a[y0:y0 + 100, x0:x0 + 100]
    if a.shape[:2] != (100, 100):
        a = np.pad(a, ((0, 100 - a.shape[0]), (0, 100 - a.shape[1]), (0, 0)))
    parts += [np.repeat(np.repeat(np.clip(a.astype(np.int32) * 4, 0, 255).astype(np.uint8), 4, 0), 4, 1),
              np.full((400, 6, 3), 90, np.uint8)]
name = f'{tag}-{size}-halo-x{x0}-y{y0}-s100-zoom4-codes-x4-area-vs-round1-vs-linbicubic.png'
Image.fromarray(np.hstack(parts[:-1])).save(m.OUT / name)
print(tag, size, 'largest band code', int(lin[y, x].max()), 'at', int(x), int(y), '; round 1 there',
      int(off[min(y, off.shape[0] - 1), x].max()), '; reference', int(ref[y, x].max()), '->', name)
