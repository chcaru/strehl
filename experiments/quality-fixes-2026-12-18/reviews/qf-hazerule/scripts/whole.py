"""Reviewer's measure of error and light over the whole picture, on the finished masters (after the restoration).

    python -B whole.py <tag> <default master> <rule master> <reference scan folder> <out folder>        about 6 GB: under locked.py

The captured sharp plane is refscan.py's `refc` (per point, the plane with the most fine contrast, read from the raws; no fold, no fusion of the
engine in it), half size, in parts of the pin. The camera's green is a sum of the master's three colours; the three numbers are fitted
on the DEFAULT master against the raws, on mid-tones, robustly, so a fault of the rule cannot enter them.

Per block of 16 x 16 half-size px:
  E      rms of (master band - raw band) over rms of the raw band; band = sigma 0.7 to 4 half px
  Eg     the same after the best single gain of the block: sharpening by the restoration does not count as error
  light  mean of the block over the raws' mean, less 1
Textured: the raw band's rms over 4 times its noise (shot + read, from the light) and over 1 % of the light, light under 0.6 of the pin, and the
reference's plane steady in the block (median absolute deviation 3 planes or less), so that one plane is the block's.
Classes: chosen by the default's failure (E > 0.5), by the RULE's failure (E > 0.5), and all textured blocks, chosen by neither arm.
Per class: medians, 90 % points, blocks better and worse by over 0.1 of E, by over 5 % of light.

Inputs that must fail it (run on the default master): shifted by 1 px of the half size; blurred by sigma 1.5; light x 1.1; and the
reference of the wrong plane (`refc` where another plane stands, made from the smallest light `low`), which must not score well.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile

tag, f0, f1, scan, out = sys.argv[1:]
scan, out = pathlib.Path(scan), pathlib.Path(out)
out.mkdir(parents=True, exist_ok=True)
H, W, N, PIN = 3168, 4752, 16, 15872.
cv2.setNumThreads(6)
half = lambda f: np.asarray(tifffile.memmap(f, mode='r')[..., :3]).reshape(H, 2, W, 2, 3).mean((1, 3), dtype=np.float32)  # noqa: E731
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)  # noqa: E731
band = lambda a: G(a, .7) - G(a, 4)  # noqa: E731
blk = lambda a: a.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
rms = lambda a: np.sqrt((blk(a).astype(np.float64) ** 2).mean(-1))  # noqa: E731

R = np.array(np.load(scan / 'refc.npy', mmap_mode='r')[1], np.float32)
idx = np.load(scan / 'cidx.npy').astype(np.float32)
m0, m1 = half(f0), half(f1)
g, r = [G(m0[..., c], 3) for c in range(3)], G(R, 3)
ok = (r > 60 / PIN) & (r < 3000 / PIN)
X, y = np.stack([v[ok][::37] for v in g], 1), r[ok][::37]
A = np.linalg.lstsq(X, y, rcond=None)[0]
for _ in range(8):      # places where the default is wrong must not pull the fit
    q = X @ A / y
    k = np.abs(q / np.median(q) - 1) < .1
    A = np.linalg.lstsq(X[k] / y[k, None], np.ones(k.sum()), rcond=None)[0]
q = X @ A / y
print('%s: green = master x %s; over the raws median %.4f, 5 to 95 %% %.3f to %.3f, kept %.2f' % (tag, A.round(4).tolist(), np.median(q), *np.percentile(q, (5, 95)), k.mean()))
A = A.astype(np.float32)
L0, L1 = m0 @ A, m1 @ A
del m0, m1, g, r

mR, bR = blk(R).mean(-1), band(R)
sR = rms(bR)
i = blk(idx)
steady = np.median(np.abs(i - np.median(i, -1, keepdims=True)), -1) <= 3
noise = np.sqrt(np.maximum(mR * PIN, 0) * .25 + 9) / PIN / 2 * .55      # four sites of a quad, two of them green; .55: the band's share. A guess, only to leave out the blank
tex = (sR > 4 * noise) & (sR > .01 * mR) & (mR < .6) & (mR > 20 / PIN) & steady
tex[[0, -1]] = tex[:, [0, -1]] = 0


def score(L):
    b = band(L)
    e = rms(b - bR) / np.maximum(sR, 1e-9)
    a = (blk(b).astype(np.float64) * blk(bR)).mean(-1) / np.maximum((blk(b).astype(np.float64) ** 2).mean(-1), 1e-18)
    eg = np.sqrt(((blk(b) * a[..., None] - blk(bR)).astype(np.float64) ** 2).mean(-1)) / np.maximum(sR, 1e-9)
    return e, eg, blk(L).mean(-1) / np.maximum(mR, 1e-6) - 1


s0, s1 = score(L0), score(L1)
res = {'blocks': int(tex.sum())}
print('   textured blocks %d of %d' % (tex.sum(), tex.size))
for n, k in (('all textured', tex), ('chosen by the default failing', tex & (s0[0] > .5)), ('chosen by the rule failing', tex & (s1[0] > .5)), ('both hold', tex & (s0[0] < .3) & (s1[0] < .5)),
             ('dim, under 60 DN', tex & (mR < 60 / PIN)), ('bright, over 1500 DN', tex & (mR > 1500 / PIN))):
    if k.sum() < 5:
        print('   %-30s %d blocks' % (n, k.sum()))
        continue
    v = [np.median(a[k]) for a in (s0[0], s1[0], s0[1], s1[1])] + [100 * np.median(np.abs(a[2][k])) for a in (s0, s1)]
    d, l = s1[0][k] - s0[0][k], np.abs(s1[2][k]) - np.abs(s0[2][k])
    res[n] = [int(k.sum()), *map(float, v), int((d < -.1).sum()), int((d > .1).sum()), int((l < -.05).sum()), int((l > .05).sum())]
    print('   %-30s %6d blocks | E %.3f to %.3f | after one gain %.3f to %.3f | light off %.1f to %.1f %% | E better %d, worse %d | light better %d, worse %d' % ((n,) + tuple(res[n])))
dE = np.where(tex, s1[0] - s0[0], 0)
dL = np.where(tex & (mR > 40 / PIN), np.abs(s1[2]) - np.abs(s0[2]), 0)
for n, d in (('E', dE), ('light', dL)):      # windows of 384 picture px, so one odd block does not lead
    w = 12
    c = cv2.boxFilter(np.clip(d, -1, 1).astype(np.float32), -1, (w, w), normalize=False)
    for sign, t in ((1, 'worse'), (-1, 'better')):
        z, o = sign * c, []
        for _ in range(8):
            j = np.unravel_index(z.argmax(), z.shape)
            o.append((int(j[1] * 32), int(j[0] * 32), round(float(z[j]), 1)))
            z[max(j[0] - w, 0):j[0] + w, max(j[1] - w, 0):j[1] + w] = -9
        res[n + ' ' + t] = o
        print('   %s %s with the rule, sum over 384 px windows, at the middle x,y: %s' % (n, t, '; '.join('%d,%d (%.1f)' % q for q in o)))
print('   made faults on the default master, all textured blocks:')
low = np.asarray(np.load(scan / 'low.npy'), np.float32)
for n, L in (('as it is', L0), ('shifted by 1', np.roll(L0, 1, 1)), ('blurred by 1.5', G(L0, 1.5)), ('light x 1.1', 1.1 * L0), ('light x 0.8', .8 * L0), ('the least light of all planes', low)):
    e, eg, f = score(L)
    res['fault ' + n] = [float(np.median(v[tex])) for v in (e, eg, np.abs(f))]
    print('      %-32s E %.3f, after one gain %.3f, light off %.1f %%' % (n, *res['fault ' + n][:2], 100 * res['fault ' + n][2]))
np.savez(out / ('whole-%s.npz' % tag), e0=s0[0], e1=s1[0], g0=s0[1], g1=s1[1], l0=s0[2], l1=s1[2], tex=tex, mR=mR, A=A)
np.save(out / ('ref-green-%s.npy' % tag), R)
json.dump(res, open(out / ('whole-%s.json' % tag), 'w'), indent=1)
