"""Pictures for the note. Every arm of one picture comes from one `develop` call form with one recipe and one baseline.

    python -B pictures.py whole <out.jpg> <long edge> <a.tif> [<b.tif> ...]      whole pictures side by side
    python -B pictures.py crops <out.png> <x,y,w,h>[;<x,y,w,h>...] <a.tif> [...]  native crops, a row a place, a column an arm
Coordinates are pixels of the developed (upright) 6336 x 9504 file. No resampling in `crops`.
"""
import sys
import numpy as np
import tifffile
from PIL import Image


def load(p):
    im = tifffile.imread(p)
    return (im >> 8).astype('u1') if im.dtype == np.uint16 else im


def main(kind, out, how, *arms):
    ims = [load(p) for p in arms]
    print([i.shape for i in ims])
    gap = 12
    if kind == 'whole':
        small = []
        for im in ims:
            s = int(how) / max(im.shape[:2])
            small.append(np.asarray(Image.fromarray(im).resize((round(im.shape[1] * s), round(im.shape[0] * s)),
                                                               Image.LANCZOS)))
        h = small[0].shape[0]
        bar = np.full((h, gap, 3), 70, 'u1')
        row = [small[0]]
        for s in small[1:]:
            row += [bar, s]
        Image.fromarray(np.hstack(row)).save(out, quality=93)
        return
    rows = []
    for spec in how.split(';'):
        x, y, w, h = map(int, spec.split(','))
        assert max(w, h) <= 400
        row = []
        for im in ims:
            row += [im[y:y + h, x:x + w], np.full((h, gap, 3), 70, 'u1')]
        rows += [np.hstack(row[:-1]), None]
    wmax = max(r.shape[1] for r in rows if r is not None)
    bar = np.full((gap, wmax, 3), 70, 'u1')
    Image.fromarray(np.vstack([bar if r is None else np.pad(r, ((0, 0), (0, wmax - r.shape[1]), (0, 0)))
                               for r in rows[:-1]])).save(out)


main(*sys.argv[1:])
