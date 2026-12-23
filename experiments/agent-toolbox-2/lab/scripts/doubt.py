"""Does disagreement between renders say where the picture is wrong?   python -B doubt.py

Truth: the haze review's reference scans (the captured plane with the most fine contrast, from the RAW files), only on blocks where that reference agrees with itself over a small and a
large patch ("firm"). A block of 32 picture px of the default is WRONG if its fine detail is off by over half (E > 0.5) or its light by over 10 %.
Doubt of a family: the largest difference between any two of its renders in the block, in the same two quantities (detail over the mean detail, light over 0.2).
Printed for each family: AUC (0.5 = blind, 1 = perfect order); how many of the wrong blocks lie in the most doubted 1, 2, 5 and 10 % of the firm blocks; and the BLIND share, the wrong blocks
where the whole family agrees better than the middle block does. Placebo: the same doubt map moved by 40 blocks. What fools it: a fault that all renders of a family share."""
import pathlib

import cv2
import numpy as np

G = pathlib.Path('G:/strehl-work')
H, W, N, PIN = 3168, 4752, 16, 15872.
gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)  # noqa: E731
band = lambda a: gb(a, .7) - gb(a, 4)  # noqa: E731
blk = lambda a: a.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
rms = lambda a: np.sqrt((blk(a).astype(np.float64) ** 2).mean(-1))  # noqa: E731
cv2.setNumThreads(6)


def truth(scan, d0):
    s = G / 'qf-review-hazerule/scan' / scan
    r = np.array(np.load(s / 'refc.npy', mmap_mode='r')[1], np.float32)
    q = np.array(np.load(s / 'refc6.npy', mmap_mode='r'), np.float32)
    q = q if q.ndim == 2 else q[1]
    b, i = band(r), blk(np.load(s / 'cidx.npy').astype(np.float32))
    sR, mR = rms(b), blk(r).mean(-1)
    steady = np.median(np.abs(i - np.median(i, -1, keepdims=True)), -1) <= 3
    noise = np.sqrt(np.maximum(mR * PIN, 0) * .25 + 9) / PIN / 2 * .55
    tex = (sR > 4 * noise) & (sR > .01 * mR) & (mR < .6) & (mR > 20 / PIN) & steady
    tex[[0, -1]] = tex[:, [0, -1]] = 0
    firm = tex & (rms(band(q) - b) / np.maximum(sR, 1e-9) < .15) & (np.abs(blk(q).mean(-1) / np.maximum(mR, 1e-6) - 1) < .03)
    e, l = rms(band(d0) - b) / np.maximum(sR, 1e-9), blk(d0).mean(-1) / np.maximum(mR, 1e-6) - 1
    return tex, firm, e, l, noise


def doubt(V, noise):
    S = [(band(v), blk(v).mean(-1)) for v in V]
    R = [rms(b) for b, _ in S]
    out = np.zeros(noise.shape)
    for i in range(len(V)):
        for j in range(i):
            d = rms(S[i][0] - S[j][0]) / ((R[i] + R[j]) / 2 + 2 * noise)
            f = np.abs(np.log((S[i][1] + 5 / PIN) / (S[j][1] + 5 / PIN))) / .2
            out = np.maximum(out, np.maximum(d, f))
    return out


def report(name, D, firm, wrong):
    f, w = D[firm], wrong[firm]
    o = np.argsort(np.argsort(f, kind='stable'), kind='stable') + 1.
    n1, n0 = w.sum(), (~w).sum()
    auc = (o[w].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    top = np.sort(f)[::-1]
    print('   %-46s AUC %.3f | wrong blocks inside the most doubted 1, 2, 5, 10 %%: %s | blind %4.1f %%' % (
        name, auc, ' '.join('%4.0f %%' % (100 * (f[w] >= top[int(len(f) * q)]).mean()) for q in (.01, .02, .05, .1)), 100 * (f[w] < np.median(f)).mean()))


L = lambda n: np.load(G / 'tb2-lab/half' / (n + '.npy'))  # noqa: E731
for scan, base, fams in (
        ('stA', 'A', {'rules that existed before: no layer, no fusion, gated': ('A', 'Anolayer', 'Anofuse', 'Agated'), 'the haze rule alone': ('A', 'Arel'), 'all five': ('A', 'Arel', 'Anolayer', 'Anofuse', 'Agated')}),
        ('stB', 'B', {'rules before: hot sites, specks': ('B', 'Bhot', 'Bspeck'), 'the haze rule alone': ('B', 'Brel'), 'planes left out: every 3rd kept': ('B', 'B3'), 'planes left out: every 6th': ('B', 'B6'), 'planes left out: 3rd, 6th, 12th': ('B', 'B3', 'B6', 'B12'),
                      'planes left out, unrestored: 3rd': ('Bu', 'B3u'), 'planes left out, unrestored: 3rd and 6th': ('Bu', 'B3u', 'B6u'), 'haze rule and every 3rd': ('B', 'Brel', 'B3')})):
    tex, firm, e, l, noise = truth(scan, L(base))
    for w, why in (((e > .5) | (np.abs(l) > .1), 'wrong in detail or light'), (e > .5, 'wrong in detail (E > 0.5)')):
        print('%s: textured %d, firm %d, %s %d (%.1f %%)' % (base, tex.sum(), firm.sum(), why, (w & firm).sum(), 100 * (w & firm).sum() / firm.sum()))
        for n, m in fams.items():
            D = doubt([L(q) for q in m], noise)
            report(n, D, firm, w)
        report('placebo: the last map moved 40 blocks', np.roll(D, (40, 40), (0, 1)), firm, w)
        report('no render at all: how dark the block is', -blk(L(base)).mean(-1), firm, w)
        report('no render at all: a bright thing within 6 blocks', cv2.dilate(blk(L(base)).max(-1).astype(np.float32), np.ones((13, 13), np.uint8)), firm, w)
        # After the first table was seen: two ways to join, by rank among the firm blocks and not by size.
        near = cv2.dilate(blk(L(base)).max(-1).astype(np.float32), np.ones((13, 13), np.uint8))
        rank = lambda D: np.interp(D, np.sort(D[firm]), np.linspace(0, 1, firm.sum()))  # noqa: E731
        pairs = [('A', q) for q in ('Arel', 'Anolayer', 'Anofuse', 'Agated')] if base == 'A' else [('B', 'Brel'), ('B', 'Bhot'), ('Bu', 'B3u')]
        report('after the fact: greatest rank over the pairs', np.max([rank(doubt([L(q) for q in m], noise)) for m in pairs], 0), firm, w)
        if base == 'B':
            report('after the fact: planes left out and bright near, mean rank', rank(doubt([L('Bu'), L('B3u')], noise)) + rank(near), firm, w)
