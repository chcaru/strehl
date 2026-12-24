"""Placed single planes of the Cyphogastra capture, as witnesses, for named rectangles only (never a whole aligned volume).

    python planes.py list              the places picked to learn from
    python planes.py cut               writes W/planes/<rect>.npy: [plane, h, w, 3] u16, DN over black + 64, times 4, native picture px

Each archive is restored into scratch, read inside its context, and removed. The capture is only read.
The four shots are assembled at their nominal one-pixel steps: every site then has a measured red, green (twice) and blue."""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import pathlib

import cv2
import numpy as np
import psutil
import rawpy
import tifffile

from common import DEPTHS, W
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb3-drawing/experiments/quality-fixes-2026-12-18/qf-javanicafinish/scripts')
import trace as TR  # noqa: E402  (placements, groups, to_sensor)

COVER = 0.9584691840040518
SW, SH = 9504, 6336
MAP = 'C:/strehl-scratch/impl/qf-javanicafinish/maps/p1-infocus.warpmap.txt'
# x, y, w, h in picture pixels
RECTS = {'pronotum': (2600, 2200, 2400, 2700), 'front': (8000, 1700, 1504, 2800), 'antenna': (7300, 4300, 1700, 1800)}
ORDER = [(0, 0), (1, 0), (1, -1), (0, -1)]        # MEASURED on plane 60: 19 DN rms at green against 53 to 87 for the other signs


def load(name):
    with tempfile.TemporaryDirectory(dir=W / 'tmp') as t:
        subprocess.run([TR.TOOL, 'restore', str(TR.C / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            a = r.raw_image[20:20 + SH, 32:32 + SW].copy()
            c = r.raw_colors[20:22, 32:34].tolist()
    assert c == [[0, 1], [3, 2]], c
    return a


def assemble(shots, order):
    """Full colour at every site from four shots one pixel apart. order[j] = (dy, dx) by which shot j's image must be rolled."""
    H, Wd = shots[0].shape
    out, n = np.zeros((H, Wd, 3), np.float32), np.zeros((H, Wd, 3), np.float32)
    col = np.empty((H, Wd), np.int8)
    col[0::2, 0::2], col[0::2, 1::2], col[1::2, 0::2], col[1::2, 1::2] = 0, 1, 1, 2
    for a, s in zip(shots, order):
        a, c = np.roll(a, s, (0, 1)), np.roll(col, s, (0, 1))
        for k in range(3):
            m = c == k
            out[..., k][m] += a[m]
            n[..., k][m] += 1
    return out / np.maximum(n, 1), n


def tiles(n=150, size=320):
    """Places to learn from: textured, one depth, spread evenly over the planes."""
    d = tifffile.imread(DEPTHS['cyphogastra'], key=0)
    c = tifffile.imread(DEPTHS['cyphogastra'], key=1)
    k = size // 16
    out = []
    for y in range(0, d.shape[0] - k, k // 2):
        for x in range(0, d.shape[1] - k, k // 2):
            q, p = d[y:y + k, x:x + k], c[y:y + k, x:x + k]
            ok = np.isfinite(q) & (p > 0)
            if ok.mean() < .95:
                continue
            lo, hi = np.percentile(q[ok], (5, 95))
            out.append((float(np.median(q[ok])), float(hi - lo), float(np.median(p[ok])), x * 16, y * 16))
    out = [t for t in out if t[1] < 12]
    out.sort(key=lambda t: -t[2])
    pick, seen = [], {}
    for t in out:                                    # at most n/20 a band of 5 planes, none overlapping
        b = int(t[0] // 5)
        if seen.get(b, 0) >= n // 18 or any(abs(t[3] - u[3]) < size and abs(t[4] - u[4]) < size for u in pick):
            continue
        seen[b] = seen.get(b, 0) + 1
        pick.append(t)
    return pick, seen


def rects():
    r = dict(RECTS)
    for i, t in enumerate(tiles()[0]):
        r['t%03d' % i] = (t[3], t[4], 320, 320)
    return r


if __name__ == '__main__':
    cv2.setNumThreads(2)
    (W / 'tmp').mkdir(exist_ok=True)
    (W / 'planes').mkdir(exist_ok=True)
    G = [(o, f) for o, t, f in TR.groups(TR.C) if t == 'base']
    if sys.argv[1] == 'list':
        p, s = tiles()
        print(len(p), sorted(s.items()))
    if sys.argv[1] == 'cut':
        R, wm = rects(), TR.placements(MAP)
        first = int(sys.argv[2]) if len(sys.argv) > 2 else 0            # resume from here; files are written, never mapped
        shapes = {'tiles': (len(G), len(R) - 3, 320, 320, 3), **{k: (len(G), R[k][3], R[k][2], 3) for k in RECTS}}
        head = {}
        for k, sh in shapes.items():
            if not first:
                np.lib.format.open_memmap(W / ('planes/%s.npy' % k), 'w+', np.uint16, sh).flush()
            m = np.load(W / ('planes/%s.npy' % k), mmap_mode='r')
            assert m.shape == sh, (k, m.shape, sh)
            head[k] = m.offset
            del m

        def put(k, j, i, q):
            with open(W / ('planes/%s.npy' % k), 'r+b') as f:
                f.seek(head[k] + 2 * int(np.prod(shapes[k][1:])) * j + i * q.nbytes)
                f.write(q.tobytes())
        proc = psutil.Process()
        top = [0]

        def one(j):
            o, f = G[j]
            shots = [load(n) for n in f]
            for i, (k, (x, y, w, h)) in enumerate(R.items()):
                c = np.array([TR.to_sensor((u, v), wm[o], COVER) for u, v in ((x, y), (x + w - 1, y), (x, y + h - 1))])
                x0, y0 = int(np.floor(c[:, 0].min())) - 8, int(np.floor(c[:, 1].min())) - 8
                x1, y1 = int(np.ceil(c[:, 0].max())) + 10, int(np.ceil(c[:, 1].max())) + 10
                x0, y0 = max(x0, 0) & ~1, max(y0, 0) & ~1
                v, _ = assemble([s[y0:min(y1, SH), x0:min(x1, SW)].astype(np.float32) - 512 for s in shots], ORDER)
                M = np.stack([(c[1] - c[0]) / (w - 1), (c[2] - c[0]) / (h - 1), c[0] - (x0, y0)], 1)
                q = cv2.warpAffine(v, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
                q = np.clip((q + 64) * 4 + .5, 0, 65535).astype(np.uint16)
                put(k, j, 0, q) if k in RECTS else put('tiles', j, i - 3, q)
            top[0] = max(top[0], proc.memory_info().rss)
            print('plane', o, 'process %.1f GB' % (top[0] / 2 ** 30), flush=True)
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(one, range(first, len(G))))
        json.dump(dict(rects=R, planes=[o for o, _ in G], depth=[t[0] for t in tiles()[0]]), open(W / 'planes/planes.json', 'w'))
        print('done, peak of this process %.1f GB' % (proc.memory_info().peak_wset / 2 ** 30))
