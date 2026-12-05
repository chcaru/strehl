"""Does the picture really translate across the stack? Flux-weighted centroid and second moment of the whole
frame (conserved under symmetric defocus), per plane, against the warp sidecar's translation and scale.
Small frames are 1/8 of full resolution (1/4 of plane px)."""
import re
import numpy as np
import tilelib as tl

s = tl.small("base")
n = s.shape[0]
H, W = s.shape[1:3]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
rows = []
for k in range(n):
    g = np.asarray(s[k][..., 1], dtype=np.float64)
    bg = np.median(g)
    v = np.clip(g - bg - 3.0, 0, None)
    v = np.minimum(v, tl.PIN * 0.5)  # glints capped so a few sites do not carry the centroid
    f = v.sum()
    cx, cy = (v * xx).sum() / f, (v * yy).sum() / f
    r2 = (v * ((xx - cx) ** 2 + (yy - cy) ** 2)).sum() / f
    rows.append((k, f, cx, cy, np.sqrt(r2)))
rows = np.array(rows)
warp = {}
for line in open("C:/Users/chris/AppData/Local/strehl/warpmaps/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt"):
    m = re.match(r"(\d+) placed .*g=([-+0-9.e]+) rot=([-+0-9.e]+) dx=([-+0-9.e]+) dy=([-+0-9.e]+)", line)
    if m:
        warp[int(m.group(1))] = tuple(float(m.group(i)) for i in range(2, 6))
ref = 91
print("plane  flux/ref   centroid dx,dy (plane px, vs plane 91)   radius/ref-1   | warp g, dx, dy")
for k in list(range(0, n, 10)) + [n - 1]:
    r = rows[k]
    print(f"{k:4d}  {r[1] / rows[ref][1]:7.3f}   {4 * (r[2] - rows[ref][2]):+8.2f} {4 * (r[3] - rows[ref][3]):+8.2f}        {r[4] / rows[ref][4] - 1:+.5f}     | {warp[k][0]:+.5f} {warp[k][2]:+7.2f} {warp[k][3]:+7.2f}")
np.save("C:/strehl-scratch/gs-quality/cubes/centroid.npy", rows)
