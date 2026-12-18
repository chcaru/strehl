"""Magenta inside near-white highlights of a master (BT.709 linear float): pixels whose luminance is over `lvl`
(master units) and whose green is under 0.85 of the mean of red and blue (a magenta cast), counted with their
components. python -I magenta.py <master.tiff> [lvl]. --control plants a magenta patch in a white highlight."""
import sys

import numpy as np
from scipy import ndimage as ndi

Y709 = np.array([0.2126, 0.7152, 0.0722], np.float32)


def count(a, lvl):
    y = a @ Y709
    bright = y > lvl
    mag = bright & (a[..., 1] < 0.85 * 0.5 * (a[..., 0] + a[..., 2]))
    lab, n = ndi.label(mag)
    sizes = ndi.sum(np.ones(mag.shape, np.float32), lab, index=np.arange(1, n + 1)) if n else np.array([])
    return int(bright.sum()), int(mag.sum()), int((sizes >= 9).sum()), lab, sizes


if sys.argv[1] == '--control':
    a = np.full((200, 200, 3), 0.1, np.float32)
    a[50:150, 50:150] = 3.0
    a[90:100, 90:100] = (3.0, 2.0, 3.0)
    b, m, big, _, _ = count(a, 1.0)
    print('control: bright', b, 'magenta px', m, 'patches >= 9 px', big, '(planted one 100 px patch)')
    sys.exit()
import tifffile
mm = tifffile.memmap(sys.argv[1])
lvl = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
tb = tm = tbig = 0
where = []
for r0 in range(0, mm.shape[0], 1024):
    a = np.asarray(mm[r0:r0 + 1024], np.float32)
    b, m, big, lab, sizes = count(a, lvl)
    tb, tm, tbig = tb + b, tm + m, tbig + big
    for k in np.argsort(sizes)[::-1][:3] if len(sizes) else []:
        if sizes[k] >= 9:
            cy, cx = ndi.center_of_mass(lab == k + 1)
            where.append((int(sizes[k]), int(cx), int(r0 + cy)))
where.sort(reverse=True)
print(sys.argv[1][-60:], 'level', lvl, 'bright px', tb, 'magenta px', tm, 'share %.4f' % (tm / max(tb, 1)),
      'patches >= 9 px', tbig, 'largest', where[:6])
