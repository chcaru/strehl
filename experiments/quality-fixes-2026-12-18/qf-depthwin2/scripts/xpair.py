"""qf-depthwin: finished-picture crops and code differences (HDR AVIF exports, or web.py's 16-bit PNG of codes).

    python -I xpair.py crop <out.png> <x> <y> <size> <zoom> <file> [...]    side by side, one transform
    python -I xpair.py diff <a> <b>                                          pixels moving by 4 codes or more

crop: PQ codes (0..1023) shown as code / 769 (the 1000-nit peak code), clipped, 8 bit: the same mapping for every
panel; nearest-neighbour zoom. Origins are in the file's own pixels.
diff: in any channel |a - b| >= 4 codes: the share of the frame, and the 256 px tiles with the largest share.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image


def load(path):
    b = pathlib.Path(path).read_bytes()
    return imagecodecs.png_decode(b) if str(path).lower().endswith('.png') else imagecodecs.avif_decode(b)


def crop(out, x, y, size, zoom, files):
    panels = []
    for f in files:
        a = load(f)[y:y + size, x:x + size, :3].astype(np.float32)
        img = (np.clip(a / 769.0, 0, 1) * 255 + 0.5).astype(np.uint8)
        if zoom > 1:
            img = img.repeat(zoom, 0).repeat(zoom, 1)
        panels.append(img)
    rule = np.full((panels[0].shape[0], 4, 3), 128, np.uint8)
    row = panels[0]
    for p in panels[1:]:
        row = np.concatenate([row, rule, p], axis=1)
    Image.fromarray(row).save(out)
    print(out, row.shape)


def diff(a, b):
    A, B = load(a).astype(np.int32), load(b).astype(np.int32)
    assert A.shape == B.shape, (A.shape, B.shape)
    mv = (np.abs(A - B).max(-1) >= 4)
    h, w = mv.shape
    T = 256
    t = mv[:h // T * T, :w // T * T].reshape(h // T, T, w // T, T).mean(axis=(1, 3))
    print('%s vs %s: %d x %d, pixels moving by 4 codes or more: %.4f (%d px)' % (a, b, w, h, mv.mean(), mv.sum()))
    order = np.argsort(t, axis=None)[::-1][:12]
    for o in order:
        ty, tx = np.unravel_index(o, t.shape)
        print('  tile (%d, %d): %.3f' % (tx * T, ty * T, t[ty, tx]))


if __name__ == '__main__':
    if sys.argv[1] == 'crop':
        crop(sys.argv[2], *(int(v) for v in sys.argv[3:7]), sys.argv[7:])
    else:
        diff(sys.argv[2], sys.argv[3])
