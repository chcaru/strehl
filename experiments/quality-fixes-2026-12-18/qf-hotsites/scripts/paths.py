"""qf-hotsites: where the alignment draws a sensor site in the finished picture, one place a plane.

`forward(sites, map, cover)` is the inverse of the finish lane's trace.py `to_sensor` (picture pixel to sensor pixel of a
plane: the similarity in CFA-plane pixels about the frame's centre)."""
import re
import struct
import numpy as np

SW, SH = 9504, 6336


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]                                   # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def forward(sx, sy, P, cover):
    """(planes, sites) arrays of picture x and y."""
    sx, sy = np.atleast_1d(sx).astype(float), np.atleast_1d(sy).astype(float)
    X, Y = [], []
    for k in sorted(P):
        ar, ai, bx, by = P[k]
        u, v = sx - (2 * bx + SW / 2 - .5), sy - (2 * by + SH / 2 - .5)
        d = ar * ar + ai * ai
        x, y = (ar * u + ai * v) / d, (-ai * u + ar * v) / d
        X.append(x / cover + SW / 2 - .5)
        Y.append(y / cover + SH / 2 - .5)
    return np.array(X), np.array(Y)
