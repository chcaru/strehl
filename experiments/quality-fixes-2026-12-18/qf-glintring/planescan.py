"""Every glint's own sharpest single plane, from the RAW files at full size, at the picture's place and scale.

    python planescan.py <subject> [most sites]        needs out/<subject>.json from subjects.py

Sites: the glints of the picture WITHOUT the layer (local maxima, 9 px, of the brightest channel, over 8 times the body level:
filled.py's rule), under the layer's mask, and alone (no other maximum over a fifth of theirs within 16 px); at most 4,000,
drawn with a fixed seed. For every plane: one shot (member 1) of every exposure. Per CFA quad the base stands where its largest
sample is under 0.72 of the pin (15872), else the longest short exposure that is, each scaled by a ratio measured on this plane.
Bilinear demosaic, then a 61 px crop round every site through the render's own map (cubic). A glint's plane is the one with the
largest 3 x 3 green mean within 2 px of the site; a plane where the site is clipped and has no short exposure is passed over.
Kept: that crop, the crop two planes on (the null: the same glint, a little out of focus), both in camera colours.
The engine is not used for any of it, only its map. Under 4 GB, so outside the render lock; below normal priority.
"""
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import psutil
import rawpy
import tifffile
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-glintring')
TOOL = 'C:/strehl-scratch/impl/qf-review-flakeline/bin/strehl-raw-archive.exe'
SW, SH, PIN, R = 9504, 6336, 15872.0, 30
cv2.setNumThreads(4)


def mosaic(path):
    path = pathlib.Path(path)
    with tempfile.TemporaryDirectory(dir=G / 'tmp') as t:
        if path.suffix == '.straw':
            subprocess.run([TOOL, 'restore', str(path), '--output-dir', t], check=True, capture_output=True)
            path = pathlib.Path(t) / path.name[:-6]
        with rawpy.imread(str(path)) as r:
            return r.raw_image[20:20 + SH, 32:32 + SW].astype(np.float32).copy() - 512


def quad(a, f):
    return f(f(a[0::2, 0::2], a[0::2, 1::2]), f(a[1::2, 0::2], a[1::2, 1::2]))


def fused(base, shorts):
    a = mosaic(base)
    top = quad(a, np.maximum)
    use, prev, ptop, k, line = top > .72 * PIN, a.copy() if shorts else a, top, 1.0, []
    for f in shorts:
        s = mosaic(f)
        stop = quad(s, np.maximum)
        g, h = prev[0::2, 1::2], s[0::2, 1::2]
        ok = (ptop < .6 * PIN) & (g > .12 * PIN) & (h > 40)
        r = float(g[ok].sum() / h[ok].sum()) if ok.sum() > 300 else float('nan')
        line.append('%.3f(%d)' % (r, ok.sum()))
        if not np.isfinite(r):
            break
        k *= r
        for y in (0, 1):
            for x in (0, 1):
                a[y::2, x::2][use] = s[y::2, x::2][use] * k
        use &= stop > .72 * PIN
        prev, ptop = s, stop
    return a, use, line


def demosaic(a):
    out = np.zeros((SH, SW, 3), np.float32)
    k = np.array([[.25, .5, .25], [.5, 1, .5], [.25, .5, .25]], np.float32)
    kg = np.array([[0, .25, 0], [.25, 1, .25], [0, .25, 0]], np.float32)
    for c, at in enumerate((((0, 0),), ((0, 1), (1, 0)), ((1, 1),))):
        m = np.zeros((SH, SW), np.float32)
        for y, x in at:
            m[y::2, x::2] = a[y::2, x::2]
        out[..., c] = cv2.filter2D(m, -1, kg if c == 1 else k, borderType=cv2.BORDER_REFLECT_101)
    return out


def sites(off, mask, most):
    p = np.array(tifffile.memmap(off)).max(-1)
    H, W = SH // 32, SW // 32
    b = np.median(p[:H * 32, :W * 32].reshape(H, 32, W, 32).swapaxes(1, 2).reshape(H, W, -1), -1)
    b = np.kron(nd.maximum_filter(b, 3), np.ones((32, 32), np.float32))
    p = p[:H * 32, :W * 32]
    peak = p == nd.maximum_filter(p, 9)
    k = peak & (p > 8 * np.maximum(b, 1e-3)) & (p > .02)
    k[:40] = k[-40:] = k[:, :40] = k[:, -40:] = False
    n = int(k.sum())
    k &= np.kron(mask, np.ones((2, 2), np.float32))[:H * 32, :W * 32] > .5
    y, x = np.nonzero(k)
    keep = []
    top = np.where(peak, p, 0)
    for i, j in zip(y, x):
        o = top[i - 16:i + 17, j - 16:j + 17].copy()
        o[14:19, 14:19] = 0
        keep.append(o.max() <= .2 * p[i, j])
    y, x = y[keep], x[keep]
    print('glints', n, 'under the mask', len(keep), 'alone', len(y), flush=True)
    i = np.sort(np.random.default_rng(3).permutation(len(y))[:most])
    return x[i], y[i], p[y[i], x[i]], (n, len(keep), len(y))


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def main(name, most=4000):
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    (G / 'tmp').mkdir(exist_ok=True)
    s = json.load(open(G / 'scan' / (name + '.json')))
    d = json.load(open(s['dump'] + '.json'))
    mask = np.fromfile(s['dump'] + '-mask.f32', np.float32).reshape(d['h'], d['w'])
    x, y, peak, counts = sites(s['off'], mask, int(most))
    w = placements(s['map'])
    K = s['cover']
    oy, ox = np.mgrid[-R:R + 1, -R:R + 1]
    n = len(x)
    best = np.full(n, -1, np.float32)
    plane = np.full(n, -1, np.int16)
    crop, after = (np.zeros((n, 2 * R + 1, 2 * R + 1, 3), np.float32) for _ in range(2))
    passed = np.zeros(n, np.int16)
    todo = [p for p in s['planes'] if p['index'] in w]
    with ThreadPoolExecutor(1) as ex:
        nxt = ex.submit(fused, todo[0]['base'], todo[0]['shorts'])
        for q, p in enumerate(todo):
            a, clipped, line = nxt.result()
            if q + 1 < len(todo):
                nxt = ex.submit(fused, todo[q + 1]['base'], todo[q + 1]['shorts'])
            rgb = demosaic(a)
            ar, ai, bx, by = w[p['index']]
            bad = nd.maximum_filter(clipped, 3)
            for lo in range(0, n, 500):
                sl = slice(lo, min(lo + 500, n))
                X = (x[sl, None, None] + ox + .5 - SW / 2) * K
                Y = (y[sl, None, None] + oy + .5 - SH / 2) * K
                sx = ar * X - ai * Y + 2 * bx + SW / 2 - .5
                sy = ai * X + ar * Y + 2 * by + SH / 2 - .5
                m = len(sx)
                c = cv2.remap(rgb, sx.reshape(-1, 2 * R + 1).astype(np.float32), sy.reshape(-1, 2 * R + 1).astype(np.float32),
                              cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).reshape(m, 2 * R + 1, 2 * R + 1, 3)
                g = nd.uniform_filter(c[:, R - 4:R + 5, R - 4:R + 5, 1], (0, 3, 3))[:, 2:-2, 2:-2].max((1, 2))
                cy, cx = (np.clip(np.round(v[:, R, R] / 2).astype(int), 0, t) for v, t in ((sy, SH // 2 - 1), (sx, SW // 2 - 1)))
                out = bad[cy, cx]
                passed[sl] += out
                i = np.arange(sl.start, sl.stop)
                win = (g > best[sl]) & ~out
                two = plane[sl] == q - 2
                after[i[two]] = c[two]
                best[i[win]], plane[i[win]], crop[i[win]] = g[win], q, c[win]
            print(p['index'], 'shorts', len(p['shorts']), line, flush=True)
    np.savez(G / 'scan' / (name + '.npz'), x=x, y=y, peak=peak, plane=plane, last=len(todo) - 1, crop=crop, after=after, passed=passed, counts=counts)
    print('done', n, 'at the ends of the stack', int(((plane <= 0) | (plane >= len(todo) - 2)).sum()))


if __name__ == '__main__':
    main(*sys.argv[1:])
