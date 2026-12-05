"""Prototype on one tile: free per-pixel selection against selection constrained to a smooth surface depth.

usage: surface_proto.py <tile> <first_plane> <last_plane> <out_tag>
Works at half resolution (one RGB sample per quad, member 1 only), highlights fused per quad from the short frame.
Writes cubes/proto-<tag>.npz with composites and depth maps.
"""
import re
import sys
import cv2
import numpy as np
from scipy import ndimage as ndi
import tilelib as tl

name, k0, k1, tag = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
base = tl.cube(name, "base")
hl = tl.cube(name, "hl")
has_hl = tl.META["has_hl"]
x0, y0 = tl.META["tiles"][name]
T = tl.META["T"]
warp = {}
for line in open("C:/Users/chris/AppData/Local/strehl/warpmaps/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt"):
    m = re.match(r"(\d+) placed .*g=([-+0-9.e]+) rot=([-+0-9.e]+) dx=([-+0-9.e]+) dy=([-+0-9.e]+)", line)
    if m:
        g, rot, dx, dy = (float(m.group(i)) for i in range(2, 6))
        warp[int(m.group(1))] = (1 + g, rot, dx, dy)
# tile origin in plane px relative to the plane centre
ox, oy = (x0 - 30) / 2 - 2376, (y0 - 20) / 2 - 1584
RATIO = 79.3
planes = list(range(k0, k1 + 1))
n = len(planes)
h = w = T // 2
cube = np.zeros((n, h, w, 3), np.float32)
for i, k in enumerate(planes):
    rgb = tl.rgb_half(np.asarray(base[k]))
    kh = k if has_hl[k] else (k - 1 if k > 0 and has_hl[k - 1] else k + 1)
    short = tl.rgb_half(np.asarray(hl[kh])) * RATIO
    pinned = (rgb >= 0.9 * tl.PIN).any(axis=2)
    pinned = ndi.binary_dilation(pinned, iterations=1)
    rgb[pinned] = np.maximum(short[pinned], 0.9 * tl.PIN * 0 + short[pinned])
    # reference -> frame: p_f = a p_r + b (centre-relative). For output pixel (u, v) of the tile in reference coordinates:
    a_re, a_im, bx, by = warp[k]
    # affine in tile pixel coordinates: p_r = (u + ox, v + oy); source tile pixel = p_f - (ox, oy)
    M = np.array([[a_re, -a_im, a_re * ox - a_im * oy + bx - ox],
                  [a_im, a_re, a_im * ox + a_re * oy + by - oy]], np.float32)
    cube[i] = cv2.warpAffine(rgb, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    if i % 10 == 0:
        print("plane", k, "pinned quads", int(pinned.sum()), flush=True)

G = cube[..., 1]
S = np.sqrt(np.maximum(np.minimum(G, 0.5 * tl.PIN), 0) + 4.0)
E = np.zeros((n, h, w), np.float32)
for i in range(n):
    band = ndi.gaussian_filter(S[i], 0.8) - ndi.gaussian_filter(S[i], 1.6)
    E[i] = ndi.gaussian_filter(band * band, 2.0)
free = E.argmax(axis=0)
peak = E.max(axis=0)
conf = peak / (E.mean(axis=0) + 1e-6)
# smooth surface: confidence-weighted, robust. Median of the free depth over a window, then a wide Gaussian.
med = ndi.median_filter(free.astype(np.float32), size=31)
wgt = np.clip(conf - 2.0, 0, 20)
num = ndi.gaussian_filter(med * wgt, 12.0)
den = ndi.gaussian_filter(wgt, 12.0) + 1e-6
surf = num / den


def take(depth):
    d = np.clip(depth, 0, n - 1.001)
    i0 = np.floor(d).astype(int)
    f = (d - i0)[..., None]
    yy, xx = np.mgrid[0:h, 0:w]
    return cube[i0, yy, xx] * (1 - f) + cube[i0 + 1, yy, xx] * f


comp_free = take(free.astype(np.float32))
comp_surf = take(surf)
vmin = cube.min(axis=0)
vmax = cube.max(axis=0)
print("depth range (planes) free", int(free.min()) + k0, int(free.max()) + k0, "surface", float(surf.min()) + k0, float(surf.max()) + k0)
print("free depth minus surface: rms planes", float(np.sqrt(((free - surf) ** 2).mean())), "share beyond 7 planes", float((np.abs(free - surf) > 7).mean()))
np.savez_compressed(f"{tl.ROOT}/proto-{tag}.npz", free=free.astype(np.int16), surf=surf.astype(np.float32), comp_free=comp_free,
                    comp_surf=comp_surf, vmin=vmin, vmax=vmax, k0=k0, conf=conf.astype(np.float32))
np.save(f"{tl.ROOT}/proto-{tag}-cube.npy", cube)
print("saved")
