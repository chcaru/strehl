"""qf-clidevelop, Part 2B: where the thin pixels that lose over half their light without the disc are, and a look at them.

    python -I losers.py <master.tiff> <pedestal> <threshold> <today.avif> <nodisc.avif> <out dir> <stem> <size> <zoom>

Thin pixels and losers as collar.py defines them. Prints the losers per 400 px tile, picks the size x size window
holding the most, and writes three panels, enlarged by `zoom` with nearest neighbour: today at T2, nodisc at T2,
and nodisc at T2 with the losers painted magenta. Also prints the window's origin and the losers' light.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pairs_lib import LUMA_2020, nits, show  # noqa: E402

master, ped, thr, A, B, out, stem = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), *sys.argv[4:8]
size, zoom = int(sys.argv[8]), int(sys.argv[9])
m = tifffile.memmap(master)
h, w = m.shape[:2]
subj = np.empty((h, w), bool)
for y0 in range(0, h, 512):
    blk = np.asarray(m[y0:y0 + 512, :, :3], np.float32)
    subj[y0:y0 + 512] = blk @ np.array([0.2126, 0.7152, 0.0722], np.float32) - ped > 4 * thr
del m
thin = subj & ~ndi.binary_opening(subj, structure=ndi.generate_binary_structure(2, 1), iterations=2)


def decode(p):
    return imagecodecs.avif_decode(pathlib.Path(p).read_bytes())


def lum(a):
    y = np.empty((h, w), np.float32)
    for y0 in range(0, h, 512):
        y[y0:y0 + 512] = nits(a[y0:y0 + 512, :, :3]) @ LUMA_2020
    return y


a = decode(A)
t = lum(a)
b = decode(B)
n = lum(b)
lost = thin & (t > 0) & (n < 0.5 * t)
print('losers', int(lost.sum()))
dens = ndi.uniform_filter(lost.astype(np.float32), size)
cy, cx = np.unravel_index(np.argmax(dens), dens.shape)
x0, y0 = int(np.clip(cx - size // 2, 0, w - size)), int(np.clip(cy - size // 2, 0, h - size))
win = (slice(y0, y0 + size), slice(x0, x0 + size))
k = lost[win]
print('window origin', (x0, y0), 'size', size, 'losers in it', int(k.sum()),
      'their light today mean %.3f nodisc mean %.3f nits' % (t[win][k].mean(), n[win][k].mean()))
va, vb = show(a[win][..., :3], 'T2'), show(b[win][..., :3], 'T2')
vc = vb.copy()
vc[k] = [1.0, 0.0, 1.0]
rule = np.full((size, 4, 3), 0.6)
img = np.concatenate([va, rule, vb, rule, vc], 1)
img = np.repeat(np.repeat(img, zoom, 0), zoom, 1)
name = '%s-%d-%d-%d-z%d-T2-today-vs-nodisc-vs-losers.png' % (stem, x0, y0, size, zoom)
Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(pathlib.Path(out) / name)
print(name)
