"""One plane's four shots at one place, decoded with LibRaw (rawpy), not with the engine, brought onto the master's grid.

    group(plane)      the four members' active areas, DN over black (cached as .npy in the scratch)
    place(...)        a crop of the master's place: camera colour, white balanced, 1.0 = the sensor's white, from
                      `assembled` (each colour from the member that measured it there), `member` m alone (bilinear) or
                      `green pair` (the two greens measured at the same scene point by different members)

The place comes from the engine's own depth-map and warp files (the cover and the plane's scale and shift), then each
colour is registered to the master there by least squares; the shift found is returned. The only resampling is one cubic
interpolation. Nothing here reads the engine's pixels except as the registration target.
"""
import json
import pathlib
import struct
import subprocess
import tempfile

import numpy as np
import rawpy
from scipy import ndimage as ndi, optimize

SCR = pathlib.Path(r'C:\strehl-scratch\impl\qf-hairspeckle')
W, H, X0, Y0, BLACK, WHITE = 9504, 6336, 32, 20, 512, 15360
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]            # (sy, sx): member m's site q sees member 0's site q + s
XYZ = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])


def camera_from_rgb(rows):
    """BT.709 to white-balanced camera colour, from the XYZ->camera rows a render log prints."""
    m = np.array(rows) @ XYZ
    return m / m.sum(1, keepdims=True)


A7CR = camera_from_rgb([[.8200, -.2976, -.0719], [-.4296, 1.2053, .2532], [-.0429, .1282, .5774]])
WB = (1.7842, 1.0, 2.5732)


def decode(folder, name):
    cache = SCR / 'raw' / (pathlib.Path(folder).name + '-' + name + '.npy')
    if cache.exists():
        return np.load(cache, mmap_mode='r')
    src = pathlib.Path(folder) / (name + '.straw')
    with tempfile.TemporaryDirectory(dir=SCR / 'tmp') as t:
        subprocess.run([str(SCR / 'bin' / 'strehl-raw-archive.exe'), 'restore', str(src), '--output-dir', t],
                       check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            v = r.raw_image_visible.copy()             # inside the context
            assert (r.raw_pattern == np.array([[0, 1], [3, 2]])).all()
    v = v[Y0:Y0 + H, X0:X0 + W].astype(np.int16) - BLACK
    np.save(cache, v)
    return v


def group(folder, frames, plane):
    n = int(frames[plane][6:12])
    return [decode(folder, 'frame-%06d.ARW' % (n + m)) for m in range(4)]


def warps(path):
    out = {}
    for ln in open(path):
        w = ln.split()
        if len(w) > 6 and w[1] == 'placed':
            out[int(w[0])] = [struct.unpack('>d', bytes.fromhex(v))[0] for v in w[2:6]]
    return out


def sites(members, y0, x0, n, which='assembled'):
    """R, G, B on member 0's photosite grid, rows y0.., columns x0.., DN over black."""
    yy, xx = np.mgrid[y0:y0 + n, x0:x0 + n]
    rgb, cnt = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 3), np.float32)
    greens = []
    for m, a in enumerate(members):
        sy, sx = SEQ[m]
        qy, qx = yy - sy, xx - sx
        c = (qy & 1) + (qx & 1)
        v = np.asarray(a[y0 - sy:y0 - sy + n, x0 - sx:x0 - sx + n], np.float32)
        greens.append(np.where(c == 1, v, np.nan))
        for k in range(3):
            rgb[..., k] += np.where(c == k, v, 0)
            cnt[..., k] += c == k
    if which == 'pair':
        g = np.sort(np.stack(greens), 0)                 # NaN last: the two members that measured green here
        first = np.stack(greens)
        i = np.argsort(np.isnan(first), 0, kind='stable')[:2]
        return np.take_along_axis(first, i, 0)
    assert (cnt[..., 0] == 1).all() and (cnt[..., 1] == 2).all() and (cnt[..., 2] == 1).all()
    return rgb / cnt


def bilinear(a, y0, x0, n):
    """Member 0 alone, each colour by bilinear interpolation of its own sites."""
    yy, xx = np.mgrid[y0 - 2:y0 + n + 2, x0 - 2:x0 + n + 2]
    c, v = (yy & 1) + (xx & 1), np.asarray(a[y0 - 2:y0 + n + 2, x0 - 2:x0 + n + 2], np.float32)
    k = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32)
    out = np.stack([ndi.convolve(np.where(c == j, v, 0), k) / ndi.convolve((c == j).astype(np.float32), k)
                    for j in range(3)], -1)
    return out[2:-2, 2:-2]


class Stack:
    def __init__(self, folder, depth_json, warpmap, master):
        j = json.load(open(depth_json))
        self.folder, self.frames = folder, [f.replace('.straw', '')[:12] + '.ARW' for f in j['frames']]
        self.k, self.warp, self.master = j['cover']['k'], warps(warpmap), master

    def where(self, plane, x, y):
        """Result pixel to the plane's photosite (its full-size coordinates)."""
        ar, ai, br, bi = self.warp[plane]
        cx, cy = 2376.0, 1584.0
        px, py = (np.asarray(x) - .5) / 2, (np.asarray(y) - .5) / 2
        rx, ry = self.k * (px - cx), self.k * (py - cy)
        return 2 * (cx + ar * rx - ai * ry + br) + .5, 2 * (cy + ai * rx + ar * ry + bi) + .5

    def place(self, plane, x, y, n, which='assembled', shifts=None):
        """-> camera colour (n, n, 3) on the master's grid at (x, y), and the shifts used, photosites per colour."""
        gx, gy = self.where(plane, np.arange(x, x + n), np.arange(y, y + n))
        x0, y0, m = int(gx[0]) - 12, int(gy[0]) - 12, n + 24
        mem = group(self.folder, self.frames, plane)
        if which == 'pair':
            a = sites(mem, y0, x0, m, 'pair')
            raw = np.stack([a[0], a[0], a[1]], -1)
        else:
            raw = sites(mem, y0, x0, m) if which == 'assembled' else bilinear(mem[which], y0 - SEQ[which][0], x0 - SEQ[which][1], m)
        raw = raw / (WHITE - BLACK) * (np.array(WB, np.float32) if which != 'pair' else 1)
        # member m's array index q sees member 0's site q + s: bilinear() above was cut there already
        target = np.nan_to_num(np.asarray(self.master[y:y + n, x:x + n, :3], np.float32)) @ A7CR.T.astype(np.float32)

        def at(c, d):
            yy, xx = np.meshgrid(gy - y0 + d[1], gx - x0 + d[0], indexing='ij')
            return ndi.map_coordinates(raw[..., c], [yy, xx], order=3, mode='nearest')

        def fit(c):
            t = ndi.gaussian_filter(target[..., c if which != 'pair' else 1], 1)
            t = t - ndi.gaussian_filter(t, 8)

            def loss(d):
                v = ndi.gaussian_filter(at(c, d), 1)
                v = v - ndi.gaussian_filter(v, 8)
                return 1 - (v * t).sum() / np.sqrt((v * v).sum() * (t * t).sum())
            best = min(((loss((i, j)), i, j) for i in range(-3, 4) for j in range(-3, 4)))
            r = optimize.minimize(loss, best[1:], method='Nelder-Mead', options=dict(xatol=.01, fatol=1e-6))
            return tuple(r.x), 1 - r.fun
        if shifts is None:
            f = [fit(c) for c in range(3)]
            shifts, self.score = [v[0] for v in f], [v[1] for v in f]
        return np.stack([at(c, shifts[c]) for c in range(3)], -1), shifts
