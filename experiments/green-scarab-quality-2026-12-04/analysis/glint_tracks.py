"""Do specular glints move sideways through focus? Track glints in the short-exposure tile cube.

usage: glint_tracks.py <tile> <first_plane> <last_plane>
Frames: member 1 of the short group (every second plane), half-resolution green, placed with the engine's own warp.
The diffuse texture between glints is registered separately (base exposure, glints masked), so glint motion is
reported RELATIVE to the surface texture of the same tile.
"""
import re
import sys
import cv2
import numpy as np
from scipy import ndimage as ndi
import tilelib as tl

name, k0, k1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
base = tl.cube(name, "base")
hl = tl.cube(name, "hl")
has_hl = tl.META["has_hl"]
x0, y0 = tl.META["tiles"][name]
T = tl.META["T"]
h = w = T // 2
warp = {}
for line in open("C:/Users/chris/AppData/Local/strehl/warpmaps/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt"):
    m = re.match(r"(\d+) placed .*g=([-+0-9.e]+) rot=([-+0-9.e]+) dx=([-+0-9.e]+) dy=([-+0-9.e]+)", line)
    if m:
        g, rot, dx, dy = (float(m.group(i)) for i in range(2, 6))
        warp[int(m.group(1))] = (1 + g, rot, dx, dy)
ox, oy = (x0 - 30) / 2 - 2376, (y0 - 20) / 2 - 1584


def place(img, k):
    a_re, a_im, bx, by = warp[k]
    M = np.array([[a_re, -a_im, a_re * ox - a_im * oy + bx - ox], [a_im, a_re, a_im * ox + a_re * oy + by - oy]], np.float32)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


planes = [k for k in range(k0, k1 + 1) if has_hl[k]]
n = len(planes)
S = np.zeros((n, h, w), np.float32)  # short exposure, DN
B = np.zeros((n, h, w), np.float32)  # base exposure, DN
for i, k in enumerate(planes):
    S[i] = place(tl.green(np.asarray(hl[k])), k)
    B[i] = place(tl.green(np.asarray(base[k])), k)
print("planes", planes[0], "..", planes[-1], "count", n)

# --- diffuse texture registration between consecutive short planes (span 2 in plane index), glints masked
def band(a):
    s = np.sqrt(np.maximum(np.minimum(a, 0.05 * tl.PIN), 0) + 4.0)
    return ndi.gaussian_filter(s, 1.0) - ndi.gaussian_filter(s, 3.0)


def lk(a, b, wgt):
    d = np.zeros(2)
    for _ in range(6):
        M = np.array([[1, 0, d[0]], [0, 1, d[1]]], np.float32)
        bs = cv2.warpAffine(b, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        gy, gx = np.gradient(0.5 * (a + bs))
        e = a - bs
        A = np.array([[(wgt * gx * gx).sum(), (wgt * gx * gy).sum()], [(wgt * gx * gy).sum(), (wgt * gy * gy).sum()]])
        r = np.array([(wgt * gx * e).sum(), (wgt * gy * e).sum()])
        d += np.linalg.solve(A, r)
    return d


diffuse = np.zeros((n, 2))
for i in range(1, n):
    glare = (B[i - 1] > 0.04 * tl.PIN) | (B[i] > 0.04 * tl.PIN)
    glare = ndi.binary_dilation(glare, iterations=6)
    a, b = band(B[i - 1]), band(B[i])
    wgt = np.minimum(ndi.gaussian_filter(a * a, 4.0), ndi.gaussian_filter(b * b, 4.0)) * (~glare)
    wgt[:16] = 0; wgt[-16:] = 0; wgt[:, :16] = 0; wgt[:, -16:] = 0
    # b(x + d) = a(x): texture at x in plane i-1 sits at x + d in plane i
    diffuse[i] = diffuse[i - 1] + lk(a, b, wgt.astype(np.float32))
print("diffuse texture residual drift against the warp, px (half-res), every 4th short plane:", np.round(diffuse[::4], 2).tolist())

# --- glints: local maxima of the through-focus maximum of the short exposure
mx = S.max(axis=0)
loc = (mx == ndi.maximum_filter(mx, size=15)) & (mx > 250.0)
loc[:20] = False; loc[-20:] = False; loc[:, :20] = False; loc[:, -20:] = False
ys, xs = np.nonzero(loc)
print("glints", len(ys))
R = 5
yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
tracks = []
for gy0, gx0 in zip(ys, xs):
    ipk = int(S[:, gy0, gx0].argmax())
    rec = {}
    for direction in (1, -1):
        cy, cx = float(gy0), float(gx0)
        i = ipk
        while 0 <= i < n:
            iy, ix = int(round(cy)), int(round(cx))
            if iy < R + 1 or ix < R + 1 or iy >= h - R - 1 or ix >= w - R - 1:
                break
            win = S[i, iy - R:iy + R + 1, ix - R:ix + R + 1]
            bg = np.median(np.concatenate([win[0], win[-1], win[:, 0], win[:, -1]]))
            v = np.maximum(win - bg, 0)
            v = np.where(v > 0.25 * v.max(), v, 0)
            tot = v.sum()
            if tot < 150 or v.max() < 60:
                break
            my_, mx_ = (v * yy).sum() / tot, (v * xx).sum() / tot
            size = np.sqrt((v * ((yy - my_) ** 2 + (xx - mx_) ** 2)).sum() / tot)
            cy, cx = iy + my_, ix + mx_
            rec[i] = (cx, cy, size, float(v.max()), tot)
            i += direction
    if len(rec) >= 5:
        idx = np.array(sorted(rec))
        arr = np.array([rec[i] for i in idx])
        tracks.append((idx, arr))
print("tracked over at least 5 short planes:", len(tracks))
vel, rng_planes, sharp_planes, resid = [], [], [], []
for idx, arr in tracks:
    kk = np.array([planes[i] for i in idx], float)
    px = arr[:, 0] - diffuse[idx, 0]
    py = arr[:, 1] - diffuse[idx, 1]
    smin = arr[:, 2].min()
    ok = arr[:, 2] < smin + 0.6
    if ok.sum() < 5:
        continue
    A = np.stack([kk[ok] - kk[ok].mean(), np.ones(ok.sum())], axis=1)
    sx, *_ = np.linalg.lstsq(A, px[ok], rcond=None)
    sy, *_ = np.linalg.lstsq(A, py[ok], rcond=None)
    r = np.hypot(px[ok] - A @ sx, py[ok] - A @ sy)
    vel.append((sx[0], sy[0]))
    rng_planes.append(kk[ok].max() - kk[ok].min())
    sharp_planes.append(np.ptp(kk[arr[:, 3] > 0.5 * arr[:, 3].max()]))
    resid.append(np.sqrt((r ** 2).mean()))
vel = np.array(vel)
rng_planes = np.array(rng_planes)
sp = np.hypot(vel[:, 0], vel[:, 1])
print("glints with a fitted track:", len(vel))
print("compact over (planes): median", np.median(rng_planes), "quartiles", np.percentile(rng_planes, [25, 75]))
print("peak brightness above half its maximum over (planes): median", np.median(sharp_planes), "quartiles", np.percentile(sharp_planes, [25, 75]))
print("speed relative to the surface texture, half-res px per plane: median", f"{np.median(sp):.3f}", "quartiles", np.percentile(sp, [25, 75, 90]).round(3))
print("mean velocity (x, y) px/plane:", vel.mean(axis=0).round(4), " scatter (sd):", vel.std(axis=0).round(4))
print("track straightness (rms residual px): median", f"{np.median(resid):.3f}")
travel = sp * rng_planes
print("sideways travel while compact, half-res px: median", f"{np.median(travel):.2f}", "quartiles", np.percentile(travel, [25, 75, 90]).round(2), " (output px = twice this)")
ang = np.degrees(np.arctan2(vel[:, 1], vel[:, 0]))
hist, _ = np.histogram(ang, bins=np.arange(-180, 181, 45), weights=sp)
print("direction histogram (speed-weighted, 45 degree bins from -180):", hist.round(2))
np.savez(f"{tl.ROOT}/glint-tracks-{name}.npz", vel=vel, rng=rng_planes, resid=np.array(resid))
