"""Web-size A/B for the finish proxies (lane screen-rest): a full-size region 1494 px square (400 px at the Web
preset's 3.733 reduction) is corrected at full size, then both arms go through the same Web emulation as
webcopy.py (display-linear Mitchell, sharpening 0.5 / 0.8 / 0.016).

  python webab.py d3 <tag> <x> <y>
  python webab.py d4 <tag> <x> <y>
"""
import subprocess
import sys

import numpy as np

import d3hue
import sr
import webcopy

kind, tag = sys.argv[1], sys.argv[2]
x, y = int(sys.argv[3]), int(sys.argv[4])
S = 1494
full = sr.load(tag, 'full')
a = full[y:y + S, x:x + S]
if kind == 'd3':
    m = np.asarray(d3hue.master(tag)[y:y + S, x:x + S], np.float64)
    A, B = d3hue.oklab(m), d3hue.oklab(d3hue.out_lin(a))
    c, h = d3hue.chroma(B), np.radians(d3hue.hue(A))
    keep = (d3hue.chroma(A) / np.maximum(A[..., 0], 1e-6) > 0.02) & (c > 0.005)
    nb = B.copy()
    nb[..., 1] = np.where(keep, c * np.cos(h), B[..., 1])
    nb[..., 2] = np.where(keep, c * np.sin(h), B[..., 2])
    lin = d3hue.gamut_cut(nb)
    b = np.round(webcopy.srgb_encode(lin) * 65535).astype(np.uint16)
else:
    sys.exit('d4 web A/B not implemented')


def reduce(u16):
    n = 400
    ax = webcopy.resample_matrix(S, n)
    lin = webcopy.srgb_decode(u16.astype(np.float64) / 65535.0)
    out = np.empty((n, n, 3))
    for ch in range(3):
        out[..., ch] = ax @ (ax @ lin[..., ch].T).T
    out = webcopy.sharpen(np.maximum(out, 0))
    return np.round(webcopy.srgb_encode(out) * 65535).astype(np.uint16)


print(sr.panel(f'{kind}-{tag}-web-region-x{x}-y{y}-s{S}-to400-today-vs-proxy', [reduce(a), reduce(b)],
               ['today, Web', 'held hue (proxy), Web']))
