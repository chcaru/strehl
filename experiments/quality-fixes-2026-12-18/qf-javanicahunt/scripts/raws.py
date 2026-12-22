"""The one raw-reading pass of the hunt. Under locked.py. The capture is only read; each archive is restored into my scratch, then removed.

    python raws.py <out folder>
For every plane the four 6 s shots go, two and two, into two independent pictures of half size (one value per colour per 2 x 2
sites, shots averaged as they are, so up to about 1.5 px of blur), placed on the picture's grid with the warp map. Kept:
  crops.npz    at each place, all planes: [plane, half (0 or 1), 128, 128, 3], DN over black, 256 x 256 picture px; and the
               same of the 0.6 s groups ([group, 128, 128, 3], all four shots averaged)
  blocks.npz   T: per plane and 64 px block, mean product of the two halves' green detail (blur 1 less blur 4 half-size px).
               The halves' noise is independent, so noise averages to nothing. L: mean green light. M: the finished master's mean
               squared detail, the same filter on the same half-size grid. K: share of the block used. Glints (over 4 times the
               median of 48 px round them in the master) and 8 px round them are left out of all three.
  dots.json    for each lone dot: the largest excess within 6 px in every shot
"""
import json
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import rawpy
import tifffile

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-javanicafinish/experiments/quality-fixes-2026-12-18/qf-javanicafinish/scripts')
import trace as TR  # noqa: E402  (another lane's, read only: placements, groups, to_sensor, excess)

COVER = 0.9584691840040518
OUT = pathlib.Path(sys.argv[1])
F = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish')
H, W = 3168, 4752
PLACES = [(2200, 1150), (2250, 1500), (2290, 1320), (1950, 1150), (3390, 4850), (3450, 5050), (2920, 4220), (3070, 4680), (3745, 4315),
          (1390, 3050), (3840, 3340), (8425, 1985), (8570, 2480), (8300, 3800), (8620, 4050), (8690, 5000), (1940, 2956), (910, 3146),
          (2056, 1790), (340, 4380), (3825, 4245), (2249, 5375), (3480, 420), (1250, 640), (8130, 3450), (1180, 655), (7205, 1290),
          (7050, 762), (4540, 125), (7915, 748), (8230, 5650), (8046, 784), (2240, 1476), (6824, 1263), (4893, 1312), (3363, 2341),
          (3400, 3700), (700, 1500), (4362, 4100), (5641, 4854), (1912, 6262), (385, 2280), (5530, 4472), (7329, 2879), (5000, 2600), (7980, 2465)]
DOTS = [(1966, 370), (2148, 22), (6286, 373), (6482, 276), (9140, 3386), (7377, 4506), (7896, 5301), (8436, 5020), (8340, 5388), (9050, 5107),
        (9025, 5576), (441, 1476), (4460, 2094), (4287, 2258), (3133, 4655), (3338, 4868), (4893, 1312), (3363, 2341)]


def load(name):
    with tempfile.TemporaryDirectory(dir=OUT) as t:
        subprocess.run([TR.TOOL, 'restore', str(TR.C / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            a = r.raw_image[20:20 + 6336, 32:32 + 9504].astype(np.float32) - 512
            c = r.raw_colors[20:22, 32:34].tolist()
    assert c == [[0, 1], [3, 2]], c
    return a


def small(a):
    return np.stack([a[0::2, 0::2], (a[0::2, 1::2] + a[1::2, 0::2]) / 2, a[1::2, 1::2]], -1)


def grid(w):
    """Where each half-size picture pixel lies in a half-size frame, as an affine for cv2.warpAffine (inverse map)."""
    f = lambda x, y: [(v - .5) / 2 for v in TR.to_sensor((2 * x + .5, 2 * y + .5), w, COVER)]     # noqa: E731
    o, u, v = np.array(f(0, 0)), np.array(f(1, 0)), np.array(f(0, 1))
    return np.stack([u - o, v - o, o], 1)


def detail(g):
    return cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 4)


def blocks(v, keep):
    s = lambda q: q[:, :W // 32 * 32].reshape(H // 32, 32, W // 32, 32).sum((1, 3))  # noqa: E731
    n = s(keep.astype(np.float32))
    return s(v * keep) / np.maximum(n, 1), n / 1024


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    wmap = TR.placements(F / 'maps' / 'p1-infocus.warpmap.txt')
    G = TR.groups(TR.C)
    base = [(o, f) for o, t, f in G if t == 'base']
    high = [(o, f) for o, t, f in G if t != 'base']
    print('base planes', len(base), 'groups', len(high), 'placed', len(wmap), flush=True)
    m = tifffile.memmap(F / 'runs/p1/master.tiff', mode='r')
    g = np.concatenate([np.asarray(m[i:i + 64, :, 1]).reshape(32, 2, W, 2).mean((1, 3)) for i in range(0, 6336, 64)]).astype(np.float32)
    med = cv2.resize(cv2.medianBlur(cv2.resize(np.maximum(g, 0), (W // 4, H // 4), interpolation=cv2.INTER_AREA), 5), (W, H))
    keep = cv2.dilate((g > 4 * np.maximum(cv2.blur(med, (25, 25)), 1e-5)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) == 0
    M, K = blocks(detail(g) ** 2, keep)
    LM, _ = blocks(g, keep)
    del med
    C = np.zeros((len(base), 2, len(PLACES), 128, 128, 3), np.float16)
    CH = np.zeros((len(high), len(PLACES), 128, 128, 3), np.float16)
    T, L = np.zeros((len(base), *M.shape), np.float32), np.zeros((len(base), *M.shape), np.float32)

    def cut(v, dst):
        for i, (x, y) in enumerate(PLACES):
            x0, y0 = min(max(x // 2 - 64, 0), W - 128), min(max(y // 2 - 64, 0), H - 128)
            dst[i] = v[y0:y0 + 128, x0:x0 + 128]

    def one(j):
        o, f = base[j]
        A, dots, half = grid(wmap[o]), [], []
        for h in (0, 1):
            acc = 0
            for n in f[2 * h:2 * h + 2]:
                a = load(n)
                dots.append([round(TR.excess(a, *TR.to_sensor(p, wmap[o], COVER), 6)[0], 1) for p in DOTS])
                acc = acc + small(a) / 2
                del a
            half.append(cv2.warpAffine(acc, A, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE))
            cut(half[h], C[j, h])
        T[j] = blocks(detail(half[0][..., 1]) * detail(half[1][..., 1]), keep)[0]
        L[j] = blocks((half[0][..., 1] + half[1][..., 1]) / 2, keep)[0]
        print('plane', o, flush=True)
        return dots

    def two(j):
        o, f = high[j]
        acc = sum(small(load(n)) for n in f) / len(f)
        cut(cv2.warpAffine(acc, grid(wmap[o]), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP), CH[j])
        print('group', o, flush=True)
    cv2.setNumThreads(2)
    with ThreadPoolExecutor(5) as ex:
        dots = list(ex.map(one, range(len(base))))
        list(ex.map(two, range(len(high))))
    np.savez(OUT / 'crops.npz', base=C, high=CH, planes=[o for o, _ in base], groups=[o for o, _ in high], places=PLACES)
    np.savez(OUT / 'blocks.npz', T=T, L=L, M=M, LM=LM, K=K, planes=[o for o, _ in base])
    json.dump(dict(dots=DOTS, planes=[o for o, _ in base], excess=dots), open(OUT / 'dots.json', 'w'))
    print('done')
