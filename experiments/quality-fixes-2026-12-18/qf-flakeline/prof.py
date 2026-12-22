"""Camera-green (and red, blue) profiles of masters along a segment: python prof.py x0,y0,w,h axis master..."""
import sys, pathlib
import numpy as np, tifffile
np.set_printoptions(linewidth=260)
V = np.array([[0.8200, -0.2976, -0.0719], [-0.4296, 1.2053, 0.2532], [-0.0429, 0.1282, 0.5774]])
S = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
C = V @ S; C /= C.sum(1, keepdims=True)
if __name__ == '__main__':
    x, y, w, h = map(int, sys.argv[1].split(',')); ax = int(sys.argv[2])
    for f in sys.argv[3:]:
        m = tifffile.memmap(f, mode='r')[y:y+h, x:x+w].astype(float).mean(ax) @ C.T
        for c in (0, 1, 2): print('%-14s %s' % (pathlib.Path(f).parent.name[-14:], 'RGB'[c]), np.round(m[:, c] * 1000).astype(int))
