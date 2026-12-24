"""Engine masters side by side under one display transform: python -B view.py OUT EV BLACK LONG [x,y,w,h] FILE LABEL [FILE LABEL ...]
The rectangle is in the pixels of the upright full-size picture; without it the whole picture is shown."""
import sys

import cv2
import numpy as np
import tifffile

import look


def load(f, rect=None):
    m = tifffile.memmap(f, mode='r')
    if rect:                                   # upright (x, y) = frame (y, W - 1 - x)
        x, y, w, h = rect
        W = m.shape[1]
        return look.up(np.ascontiguousarray(m[x:x + w, W - y - h:W - y]).astype(np.float32))
    return look.up(np.stack([cv2.resize(np.ascontiguousarray(m[..., i]), (m.shape[1] // 4, m.shape[0] // 4), interpolation=cv2.INTER_AREA) for i in range(3)], -1))


if __name__ == '__main__':
    out, ev, black, long = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
    a = sys.argv[5:]
    rect = tuple(map(int, a.pop(0).split(','))) if ',' in a[0] else None
    ims = []
    for f, t in zip(a[::2], a[1::2]):
        v = load(f, rect)
        v = v if rect else look.fitin(v, long)
        ims.append(look.label(look.show(v, None, ev, black), t))
    look.save(out, look.row(ims))
