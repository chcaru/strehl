"""The record's crops: sharp plane, baseline, cure 2, cure 3. Above at native pixels, below every pixel drawn 4 x 4. far: three places far from any pit, planes by the group's choice."""
import json, numpy as np, cv2, replay as r, cure as c
from bench.detail import picture
D = 'C:/strehl-scratch/impl/wt/qf-pitdiscs/experiments/quality-fixes-2026-12-18/qf-pitdiscs/'; w = r.window(); a = [np.load(r.G / f'out/{n}.npy', mmap_mode='r') for n in ('my-rule', 'c2', 'c3')]
S = np.rot90(c.coarse_share(r.weights(True), 4).numpy(), 1, (1, 2)); P = json.load(open(r.G / 'out/places.json'))
def sheet(x, y, k, h=48):
    x, y = x - 3072, y - 2560; k = k or w.numbers[int(S[:, y // 32, x // 32].argmax())]; s = np.s_[y - h:y + h, x - h:x + h]; p = [np.asarray(v[s]) * np.array([2, 1, 1.6]) for v in [w.planes[k]] + a]
    top = float(np.clip(5 * np.median(p[1][..., 1]), 150, 6000)); i = [picture(v, 0, top) for v in p]; g = lambda hh, ww: np.full((hh, ww, 3), 90, np.uint8)
    big = np.concatenate([np.concatenate([v.repeat(4, 0).repeat(4, 1), g(8 * h, 8)], 1) for v in i], 1); nat = g(2 * h, big.shape[1])
    for q, v in enumerate(i): nat[:, q * (2 * h + 8):q * (2 * h + 8) + 2 * h] = v
    print(x + 3072, y + 2560, 'plane', k, 'white at', top); return np.concatenate([nat, g(8, big.shape[1]), big, g(16, big.shape[1])], 0)
for n, (x, y, k) in {'first-pit': (4950, 3580, 84), 'second-pit': (4590, 3805, 95)}.items(): cv2.imwrite(D + n + '-cured.png', sheet(x, y, k)[..., ::-1])
cv2.imwrite(D + 'far.png', np.concatenate([sheet(*P[n], None) for n in ('skin 1', 'skin 3', 'glint 2')], 0)[..., ::-1])
