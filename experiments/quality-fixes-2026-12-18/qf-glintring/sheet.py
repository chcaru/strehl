"""Native crops of several pictures side by side, one display transform a sheet, places and sizes in the caption file.

    python sheet.py OUT.png <crop px> <enlargement> x,y[;x,y ...] NAME=FILE [NAME=FILE ...] [--gain G]

Rows are places (the crop's centre), columns the files. 16-bit pictures (developed, sRGB) are shown as they are; float masters get
gain x value through the sRGB curve, clipped at white. Enlarged by whole numbers, nearest neighbour. OUT.png.txt says what is where."""
import sys

import numpy as np
import tifffile
from PIL import Image


def show(a, gain):
    if a.dtype == np.uint16:
        return (a >> 8).astype(np.uint8)
    if a.dtype == np.uint8:
        return a
    v = np.clip(np.nan_to_num(a) * gain, 0, 1)
    v = np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055)
    return np.round(v * 255).astype(np.uint8)


def main():
    a = sys.argv[1:]
    gain = float(a.pop(a.index('--gain') + 1)) if '--gain' in a else 1.0
    a = [v for v in a if v != '--gain']
    out, n, z, at = a[0], int(a[1]), int(a[2]), [tuple(int(v) for v in q.split(',')) for q in a[3].split(';')]
    cols = []
    for f in a[4:]:
        m = tifffile.memmap(f.split('=', 1)[1])
        cell = []
        for x, y in at:
            c = show(np.array(m[max(y - n // 2, 0):y - n // 2 + n, max(x - n // 2, 0):x - n // 2 + n, :3]), gain)
            c = np.pad(c, ((0, n - c.shape[0]), (0, n - c.shape[1]), (0, 0)))
            cell.append(np.pad(c.repeat(z, 0).repeat(z, 1), ((0, 6), (0, 6), (0, 0)), constant_values=128))
        cols.append(np.concatenate(cell, 0))
    Image.fromarray(np.concatenate(cols, 1)).save(out)
    open(out + '.txt', 'w', newline='\n').write('%s: crops of %d px at x%d, centres %s; columns %s%s\n' % (
        out.replace('\\', '/').split('/')[-1], n, z, a[3], ' | '.join(f.split('=')[0] for f in a[4:]), '; float masters at gain %g' % gain))


main()
