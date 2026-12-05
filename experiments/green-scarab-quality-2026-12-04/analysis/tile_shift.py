"""Measured shift of a tile's in-focus content between two planes, against the warp sidecar's prediction.

usage: tile_shift.py <tile> <span> <first> <last> [step]
Shifts are in plane px (half-resolution green). Measurement: weighted Lucas-Kanade on a fine band of the
square-root image, weights = fine energy common to both planes (so only what is sharp in both votes), glints capped.
"""
import re
import sys
import numpy as np
from scipy import ndimage as ndi
import tilelib as tl

name, span, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else span
c = tl.cube(name)
warp = {}
for line in open("C:/Users/chris/AppData/Local/strehl/warpmaps/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt"):
    m = re.match(r"(\d+) placed .*g=([-+0-9.e]+) rot=([-+0-9.e]+) dx=([-+0-9.e]+) dy=([-+0-9.e]+)", line)
    if m:
        g, rot, dx, dy = (float(m.group(i)) for i in range(2, 6))
        warp[int(m.group(1))] = (complex(1 + g, rot), complex(dx, dy))
x0, y0 = tl.META["tiles"][name]
T = tl.META["T"]
# tile centre in plane px relative to the plane centre (visible RAW -> active area offset about 30, 20)
pc = complex((x0 + T / 2 - 30) / 2 - 2376, (y0 + T / 2 - 20) / 2 - 1584)


def prep(k):
    g = tl.green(np.asarray(c[k]))
    g = np.minimum(g, 0.25 * tl.PIN)
    s = np.sqrt(np.maximum(g, 0) + 4.0)
    band = ndi.gaussian_filter(s, 1.0) - ndi.gaussian_filter(s, 3.0)
    e = ndi.gaussian_filter(band * band, 6.0)
    return band, e


def lk(a, b, w, iters=6):
    """shift d such that b(x + d) ~ a(x)."""
    d = np.zeros(2)
    for _ in range(iters):
        bs = ndi.shift(b, (-d[1], -d[0]), order=3, mode="nearest")
        gy, gx = np.gradient(bs)
        e = a - bs
        A = np.array([[(w * gx * gx).sum(), (w * gx * gy).sum()], [(w * gx * gy).sum(), (w * gy * gy).sum()]])
        r = np.array([(w * gx * e).sum(), (w * gy * e).sum()])
        dd = np.linalg.solve(A, r)
        d += dd
        if np.abs(dd).max() < 1e-3:
            break
    return d


print(f"tile {name}: centre {pc.real:+.0f},{pc.imag:+.0f} plane px from the plane centre; span {span}")
print("planes     measured dx,dy   warp dx,dy    difference   (sharp share)")
tot_m, tot_w = np.zeros(2), np.zeros(2)
for i in range(first, last - span + 1, step):
    j = i + span
    ba, ea = prep(i)
    bb, eb = prep(j)
    w = np.minimum(ea, eb)
    thr = np.percentile(w, 70)
    w = np.where(w > thr, w, 0)
    m = 24
    w[:m] = 0; w[-m:] = 0; w[:, :m] = 0; w[:, -m:] = 0
    # coarse integer search first (phase correlation on the weighted band)
    d = lk(ba, bb, w)
    # warp prediction: where a reference point p_ref lands in frame k is a_k p + b_k
    ai, bi = warp[i]
    aj, bj = warp[j]
    # take the reference point seen at the tile centre in frame i
    pr = (pc - bi) / ai
    pj = aj * pr + bj
    wd = pj - pc
    share = float((ea > 4 * np.median(ea)).mean())
    print(f"{i:3d}->{j:3d}   {d[0]:+6.2f} {d[1]:+6.2f}   {wd.real:+6.2f} {wd.imag:+6.2f}   {d[0] - wd.real:+6.2f} {d[1] - wd.imag:+6.2f}   ({share:.2f})")
    tot_m += d
    tot_w += np.array([wd.real, wd.imag])
print("sum       ", np.round(tot_m, 2), " warp", np.round(tot_w, 2))
