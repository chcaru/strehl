"""Prototype results side by side, one transform for all: python -B sheet.py SUBJECT OUT EV BLACK LONG [x,y,w,h] NAME LABEL ...
NAME: a file render/<subject>-NAME.npy, or 'engine' for the product's own master. The rectangle is in upright half-size pixels."""
import sys

import numpy as np

import columns as C
import look


def get(subject, name, rect=None):
    if name == 'engine':
        v = look.master(subject)
    else:
        v = np.load(C.ROOT / 'render' / ('%s-%s.npy' % (subject, name)), mmap_mode='r')
    if rect:
        x, y, w, h = rect
        v = v[x:x + w, v.shape[1] - y - h:v.shape[1] - y]
    return look.up(np.array(v, np.float32))


def matrix(subject):
    f = C.ROOT / subject / 'matrix.npy'
    if not f.exists():
        np.save(f, look.fit(subject, np.load(C.ROOT / 'render' / ('%s-fold.npy' % subject), mmap_mode='r')))
    return np.load(f)


if __name__ == '__main__':
    subject, out, ev, black, long = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
    a = sys.argv[6:]
    rect = tuple(map(int, a.pop(0).split(','))) if ',' in a[0] else None
    M = matrix(subject)
    ims = []
    for n, t in zip(a[::2], a[1::2]):
        v = get(subject, n, rect)
        v = v if n == 'engine' else v @ M.T
        ims.append(look.label(look.show(v if rect else look.fitin(v, long), None, ev, black), t))
    look.save(out, look.row(ims))
