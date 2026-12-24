"""The review's own reference: every glint's sharpest plane from ALL FOUR shots of its pixel-shift group, no demosaic.

    python truth.py <subject> <sites.npz> OUT.npz

In a four-shot group each scene point is seen once through red, once through blue and twice through green, so the plane's colours are
measured at every pixel; nothing is interpolated between colours. The author's reference is one shot, bilinear demosaiced, which spreads
a point of light by itself. Exposures are put together per scene pixel and colour: the longest exposure whose sample stands under
0.72 of the pin (15872) in all four shots of the pixel. Ratios between exposures are measured on the plane.
Every plane of the stack is read, and every site keeps the plane where its 3 x 3 green mean within 2 px is largest, the crop there,
and the crop two planes on (the null). Only the render's alignment map is taken from the engine.
sites.npz: x, y. OUT.npz: x, y, plane, last, crop (camera colours, 61 px), after, value (the 3 x 3 green mean of every plane)."""
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import cv2
import numba as nb
import numpy as np
import psutil
import rawpy
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-review-glintring')
TOOL = 'C:/strehl-scratch/impl/qf-review-flakeline/bin/strehl-raw-archive.exe'
SW, SH, PIN, R = 9504, 6336, 15872.0, 30
# (dy, dx) of shots 1 to 4, found by shift.py
MOVE = ((0, 0), (-1, 0), (-1, 1), (0, 1))
cv2.setNumThreads(4)
nb.set_num_threads(6)


def mosaic(path):
    path = pathlib.Path(path)
    (G / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=G / 'tmp') as t:
        if path.suffix == '.straw':
            subprocess.run([TOOL, 'restore', str(path), '--output-dir', t], check=True, capture_output=True)
            path = pathlib.Path(t) / path.name[:-6]
        with rawpy.imread(str(path)) as r:
            return r.raw_image[20:20 + SH, 32:32 + SW].astype(np.float32).copy() - 512


@nb.njit(parallel=True, cache=True)
def put(rgb, top, a, dy, dx):
    H, W = a.shape
    for y in nb.prange(H):
        sy = y + dy
        if sy < 0 or sy >= H:
            sy = min(max(sy, 0), H - 1)
        for x in range(W):
            sx = min(max(x + dx, 0), W - 1)
            v = a[sy, sx]
            if v > top[y, x]:
                top[y, x] = v
            p, q = (y + dy) % 2, (x + dx) % 2
            if p == q:
                rgb[y, x, 2 * p] += v
            else:
                rgb[y, x, 1] += .5 * v


@nb.njit(parallel=True, cache=True)
def ratio(prev, ptop, b):
    H, W = ptop.shape
    n, d, c = np.zeros(H), np.zeros(H), np.zeros(H)
    for y in nb.prange(H):
        for x in range(W):
            if ptop[y, x] < .6 * PIN and prev[y, x, 1] > .1 * PIN and b[y, x, 1] > 30:
                n[y] += prev[y, x, 1]
                d[y] += b[y, x, 1]
                c[y] += 1
    return n.sum(), d.sum(), c.sum()


@nb.njit(parallel=True, cache=True)
def take(a, b, k, use, stop):
    H, W = use.shape
    for y in nb.prange(H):
        for x in range(W):
            if use[y, x]:
                for c in range(3):
                    a[y, x, c] = b[y, x, c] * k
                use[y, x] = stop[y, x] > .72 * PIN


def group(paths, ex):
    """RGB (green the mean of its two shots) and the largest sample of the four at each scene pixel."""
    f = list(ex.map(mosaic, paths))
    rgb, top = np.zeros((SH, SW, 3), np.float32), np.zeros((SH, SW), np.float32)
    for a, (dy, dx) in zip(f, MOVE):
        put(rgb, top, a, dy, dx)
    return rgb, top


def fused(p, ex):
    a, top = group(p['base'], ex)
    use, line, k, prev, ptop = top > .72 * PIN, [], 1.0, None, top
    for s in p['shorts']:
        prev = a.copy() if prev is None else prev
        b, stop = group(s, ex)
        n, d, c = ratio(prev, ptop, b)
        r = n / d if c > 300 else float('nan')
        line.append('%.3f(%d)' % (r, c))
        if not np.isfinite(r):
            break
        k *= r
        take(a, b, k, use, stop)
        prev, ptop = b, stop
    return a, use, line


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def planes_of(cap, depth_json):
    """Every plane: its index in the map, its four base frames, and the four frames of each shorter exposure, longest first."""
    d = json.load(open(depth_json))
    index = {n.replace('.straw', ''): i for i, n in enumerate(d['frames'])}
    base, short = {}, {}
    real = lambda f: next(str(p) for p in (cap / (f + '.straw'), cap / f) if p.exists())      # noqa: E731
    for s in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        if e['event'] != 'capture_buffered':
            continue
        q = e['data']
        names = [f['name'] for f in q['response']['files']]
        c = q['exposure']['shutter']
        if (q.get('tier') or 'base') == 'base':
            if names[0] in index:
                base[q['ordinal']] = names
        else:
            short.setdefault(q['ordinal'], {})[(c >> 16) / (c & 0xffff)] = names
    return [dict(index=index[base[p][0]], base=[real(f) for f in base[p]], shorts=[[real(f) for f in v] for _, v in sorted(short.get(p, {}).items(), reverse=True)])
            for p in sorted(base)], (d['cover']['k'] if isinstance(d.get('cover'), dict) else 1.0)


def main(name, sites, out):
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    s = json.load(open('C:/strehl-scratch/impl/qf-review-glintring/subjects.json'))[name]
    todo, K = planes_of(pathlib.Path(s['cap']), s['depth'])
    w = placements(s['map'])
    todo = [p for p in todo if p['index'] in w]
    z = np.load(sites)
    x, y = z['x'], z['y']
    n = len(x)
    oy, ox = np.mgrid[-R:R + 1, -R:R + 1]
    best, plane = np.full(n, -1, np.float32), np.full(n, -1, np.int16)
    crop, after = (np.zeros((n, 2 * R + 1, 2 * R + 1, 3), np.float32) for _ in range(2))
    value = np.zeros((n, len(todo)), np.float32)
    with ThreadPoolExecutor(4) as ex:
        for q, p in enumerate(todo):
            rgb, clipped, line = fused(p, ex)
            ar, ai, bx, by = w[p['index']]
            for lo in range(0, n, 500):
                sl = slice(lo, min(lo + 500, n))
                X = (x[sl, None, None] + ox + .5 - SW / 2) * K
                Y = (y[sl, None, None] + oy + .5 - SH / 2) * K
                sx = (ar * X - ai * Y + 2 * bx + SW / 2 - .5).astype(np.float32)
                sy = (ai * X + ar * Y + 2 * by + SH / 2 - .5).astype(np.float32)
                m = len(sx)
                c = cv2.remap(rgb, sx.reshape(-1, 2 * R + 1), sy.reshape(-1, 2 * R + 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).reshape(m, 2 * R + 1, 2 * R + 1, 3)
                g = nd.uniform_filter(c[:, R - 4:R + 5, R - 4:R + 5, 1], (0, 3, 3))[:, 2:-2, 2:-2].max((1, 2))
                cy, cx = np.clip(np.round(sy[:, R, R]).astype(int), 0, SH - 1), np.clip(np.round(sx[:, R, R]).astype(int), 0, SW - 1)
                value[sl, q] = g
                i = np.arange(sl.start, sl.stop)
                win = (g > best[sl]) & ~clipped[cy, cx]
                two = plane[sl] == q - 2
                after[i[two]] = c[two]
                best[i[win]], plane[i[win]], crop[i[win]] = g[win], q, c[win]
            print(p['index'], line, flush=True)
    np.savez(out, x=x, y=y, plane=plane, last=len(todo) - 1, crop=crop, after=after, value=value)
    print('done', n, 'no plane', int((plane < 0).sum()), 'at the ends', int(((plane == 0) | (plane >= len(todo) - 2)).sum()))


if __name__ == '__main__':
    main(*sys.argv[1:])
