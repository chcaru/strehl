"""Census lane: single focal planes from the RAWs, placed on the master's lattice, for crops.

A plane's base four-shot group is restored into scratch (the capture is only read), decoded with rawpy
(raw_image_visible copied inside the context, active area, black removed), assembled to camera RGB at every
photosite with the A7CR's fixed sequence (member m's photosite q sees member 0's q + s_m; nominal assembly,
no sub-photosite correction), and resampled onto the master's pixel lattice through the render's own warp
map (the in-focus map the engine chose, read from the lane's private cache) and coverage scale, with a cubic
B-spline (scipy map_coordinates order 3, prefiltered). A residual translation against the master crop is
measured by phase correlation and reported; `refine=True` applies it.

Not the engine's path: no sub-photosite member compensation, no lateral colour correction, no highlight
fusion, no site lift. Good to about a tenth of a pixel after refinement; used for looking and for the
occlusion prototype, not for detail budgets.
"""
import concurrent.futures as cf
import json
import os
import pathlib
import re
import struct
import subprocess
import sys

import numpy as np
import rawpy
from scipy import ndimage as ndi

ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
SCR = pathlib.Path('C:/strehl-scratch/frontier/census')
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]   # (sy, sx) per member, audit capture lane (register.A7CR_SEQUENCE)
AUDIT = pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'capture'
sys.path.insert(0, str(AUDIT))


def base_groups(stack):
    """plane (1-based) -> the last complete base group's four file names."""
    os.environ.setdefault('AUDIT_SCRATCH', str(SCR / 'audit-tmp'))
    import common  # noqa: E402 - the audit's journal reader
    out = {}
    for g in common.groups(stack):
        if g['tier'] == 'base' and g['members'] == 4 and g['plane'] is not None:
            out[g['plane']] = g
    return out


def decode(stack, name, tmp):
    tmp = pathlib.Path(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    src = pathlib.Path(stack) / (name + '.straw')
    if src.exists():
        subprocess.run([str(ARCHIVE), 'restore', str(src), '--output-dir', str(tmp)], check=True, capture_output=True)
        path, temp = tmp / name, True
    else:
        path, temp = pathlib.Path(stack) / name, False
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            sizes = raw.sizes
            wb = np.array(raw.camera_whitebalance[:3], dtype=np.float32)
    finally:
        if temp:
            path.unlink()
    t, l, h, w = sizes.crop_top_margin, sizes.crop_left_margin, sizes.crop_height, sizes.crop_width
    img = img[t:t + h, l:l + w]
    colour = np.array([[desc[pat[y, x]] for x in (0, 1)] for y in (0, 1)])
    cfa = img.astype(np.float32)
    for y in (0, 1):
        for x in (0, 1):
            cfa[y::2, x::2] -= black[pat[y, x]]
    return cfa, img >= 16381, colour, wb


def group_rgb(stack, files, box, cache=None):
    """Assemble camera RGB (R, G mean of two, B) and the clip mask over box = (x0, y0, w, h) in sensor px
    of member 0's lattice. -> rgb (h, w, 3) float32 DN, clipped (h, w) bool, wb."""
    key = None
    if cache is not None:
        key = pathlib.Path(cache) / ('%s-%d-%d-%d-%d.npz' % (files[0].split('.')[0], *box))
        if key.exists():
            z = np.load(key)
            return z['rgb'], z['clip'], z['wb']
    x0, y0, w, h = box
    with cf.ThreadPoolExecutor(4) as ex:
        dec = list(ex.map(lambda a: decode(stack, a[1], SCR / 'tmp' / ('m%d-%d' % (os.getpid(), a[0]))), enumerate(files)))
    H, W = dec[0][0].shape
    rgb = np.zeros((h, w, 3), np.float32)
    cnt = np.zeros((h, w, 3), np.float32)
    clip = np.zeros((h, w), bool)
    yy = np.arange(y0, y0 + h)[:, None]
    xx = np.arange(x0, x0 + w)[None, :]
    for (cfa, cl, colour, wb), (sy, sx) in zip(dec, SEQ):
        qy, qx = yy - sy, xx - sx          # member's photosite that sees member 0's site p
        ok = (qy >= 0) & (qy < H) & (qx >= 0) & (qx < W)
        qyc, qxc = np.clip(qy, 0, H - 1), np.clip(qx, 0, W - 1)
        v = cfa[qyc, qxc]
        clip |= cl[qyc, qxc] & ok
        col = colour[qyc % 2, qxc % 2]
        for i, c in enumerate('RGB'):
            sel = (col == c) & ok
            rgb[..., i][sel] += v[sel]
            cnt[..., i][sel] += 1
    rgb /= np.maximum(cnt, 1)
    wb = dec[0][3]
    if key is not None:
        key.parent.mkdir(parents=True, exist_ok=True)
        np.savez(key, rgb=rgb, clip=clip, wb=wb)
    return rgb, clip, wb


def read_map(cache_dir):
    """The in-focus map if the cache holds one, else the ordinary one. -> dict idx -> (a complex, b complex), meta."""
    maps = sorted(pathlib.Path(cache_dir).glob('*.warpmap.txt'))
    chosen = None
    for p in maps:
        if 'S4-infocus' in p.read_text()[:2000]:
            chosen = p
    chosen = chosen or maps[0]
    out, meta = {}, {'path': str(chosen)}
    for line in chosen.read_text().splitlines():
        if line.startswith('plane '):
            w, h = line.split()[1].split('x')
            meta['plane'] = (int(w), int(h))
        elif line.startswith('reference '):
            meta['reference'] = int(line.split()[1])
        elif line.startswith('strategy '):
            meta['strategy'] = line.split()[1]
        m = re.match(r'^(\d+) placed ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})', line)
        if m:
            v = [struct.unpack('>d', bytes.fromhex(m.group(i)))[0] for i in range(2, 6)]
            out[int(m.group(1))] = (complex(v[0], v[1]), complex(v[2], v[3]))
    return out, meta


def coverage(log):
    m = re.findall(r'field of view scaled to ([0-9.]+)', pathlib.Path(log).read_text(errors='replace'))
    return float(m[-1]) if m else 1.0


class Placer:
    """Master pixel -> a frame's sensor pixel (member 0's lattice) through the render's map and coverage."""

    def __init__(self, tag, stack):
        self.tag, self.stack = tag, pathlib.Path(stack)
        self.maps, self.meta = read_map(SCR / 'cache' / self.stack.name)
        self.cover = coverage(SCR / 'out' / tag / 'log.txt')
        self.pw, self.ph = self.meta['plane']
        self.groups = base_groups(stack)

    def to_sensor(self, idx, X, Y):
        """idx: 0-based frame index of the map (= plane - 1). X, Y master px (arrays). -> sensor x, y."""
        a, b = self.maps[idx]
        px = self.cover * ((X + 0.5) / 2.0 - self.pw / 2.0)
        py = self.cover * ((Y + 0.5) / 2.0 - self.ph / 2.0)
        z = a * (px + 1j * py) + b
        return 2.0 * (z.real + self.pw / 2.0) - 0.5, 2.0 * (z.imag + self.ph / 2.0) - 0.5

    def plane_crop(self, idx, x, y, w, h, shift=(0.0, 0.0), pad=8):
        """Camera RGB of plane idx resampled onto master pixels [x, x+w) x [y, y+h). shift (dx, dy) in sensor px
        is added to the sampling position. -> rgb (h, w, 3), clip (h, w) (nearest), wb."""
        X, Y = np.meshgrid(np.arange(x, x + w, dtype=np.float64), np.arange(y, y + h, dtype=np.float64))
        sx, sy = self.to_sensor(idx, X, Y)
        sx, sy = sx + shift[0], sy + shift[1]
        x0, y0 = int(np.floor(sx.min())) - pad, int(np.floor(sy.min())) - pad
        x1, y1 = int(np.ceil(sx.max())) + pad + 1, int(np.ceil(sy.max())) + pad + 1
        g = self.groups[idx + 1]
        rgb, clip, wb = group_rgb(self.stack, g['files'], (x0, y0, x1 - x0, y1 - y0), cache=SCR / 'groupcache' / self.tag)
        out = np.empty((h, w, 3), np.float32)
        for c in range(3):
            out[..., c] = ndi.map_coordinates(rgb[..., c], [sy - y0, sx - x0], order=3, mode='nearest')
        cl = ndi.map_coordinates(clip.astype(np.float32), [sy - y0, sx - x0], order=1, mode='nearest') > 0.05
        return out, cl, wb


def phase_shift(a, b):
    """Translation of b against a (dy, dx) to about 1/50 px: windowed phase correlation, parabolic peak."""
    win = np.hanning(a.shape[0])[:, None] * np.hanning(a.shape[1])[None, :]
    A = np.fft.rfft2((a - a.mean()) * win)
    B = np.fft.rfft2((b - b.mean()) * win)
    R = A * np.conj(B)
    R /= np.maximum(np.abs(R), 1e-12)
    # keep the low half of the band: defocus and noise dominate the top
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    R *= np.exp(-(fy ** 2 + fx ** 2) / (2 * 0.12 ** 2))
    c = np.fft.irfft2(R, s=a.shape)
    iy, ix = np.unravel_index(np.argmax(c), c.shape)

    def para(m1, z, p1):
        d = m1 - 2 * z + p1
        return 0.0 if d == 0 else 0.5 * (m1 - p1) / d
    dy = iy + para(c[iy - 1, ix], c[iy, ix], c[(iy + 1) % c.shape[0], ix])
    dx = ix + para(c[iy, ix - 1], c[iy, ix], c[iy, (ix + 1) % c.shape[1]])
    if dy > a.shape[0] / 2:
        dy -= a.shape[0]
    if dx > a.shape[1] / 2:
        dx -= a.shape[1]
    return dy, dx


def fit_colour(rgb, master):
    """3x3 least squares from camera RGB to the master's linear RGB over a crop. -> matrix (3, 3)."""
    A = rgb.reshape(-1, 3).astype(np.float64)
    B = master.reshape(-1, 3).astype(np.float64)
    M, *_ = np.linalg.lstsq(A, B, rcond=None)
    return M.T.astype(np.float32)


if __name__ == '__main__':
    # self-check: python frames.py <tag> <stack> <plane index> <x> <y> [size]
    tag, stack, idx, x, y = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    size = int(sys.argv[6]) if len(sys.argv) > 6 else 256
    import tifffile
    P = Placer(tag, stack)
    m = tifffile.memmap(str(SCR / 'out' / tag / 'master.tiff'), mode='r')
    mc = np.asarray(m[y:y + size, x:x + size, :3], np.float32)
    rgb, cl, wb = P.plane_crop(idx, x, y, size, size)
    dy, dx = phase_shift(mc[..., 1], rgb[..., 1])
    print('map', P.meta, 'cover', P.cover, 'residual of the plane against the master (dy, dx) px', round(dy, 3), round(dx, 3))
    rgb2, cl, wb = P.plane_crop(idx, x, y, size, size, shift=(-dx, -dy))
    dy2, dx2 = phase_shift(mc[..., 1], rgb2[..., 1])
    print('after applying it', round(dy2, 3), round(dx2, 3))
    M = fit_colour(rgb2, mc)
    print('colour fit', np.round(M, 4).tolist(), 'wb', wb)
