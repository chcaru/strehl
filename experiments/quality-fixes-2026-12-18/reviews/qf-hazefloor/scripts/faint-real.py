"""Real faint texture on the finished masters: blocks the textured mask leaves out as well.   python -B faint-real.py <tag> <scan folder> <default> <rule> <floor>
Blocks of 32 px whose captured plane of most contrast has detail (0.7 to 4 half px) under 8 % of its light, but over 1.5 times what noise alone gives, and which lie on lit skin (light over 30 DN).
Prints how far floor and default are from it, and the places where the floor differs most from the rule and from the default."""
import sys

import cv2
import numpy as np
import tifffile

tag, S, *fs = sys.argv[1:6]
H, W, N = 3168, 4752, 16
G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q)  # noqa: E731
band = lambda v: G(v, .7) - G(v, 4)  # noqa: E731
blk = lambda v: v.reshape(H // N, N, W // N, N).mean((1, 3))  # noqa: E731
rms = lambda v: np.sqrt(blk(v.astype(np.float64) ** 2))  # noqa: E731
pick = lambda n: np.array((lambda v: v if v.ndim == 2 else v[1])(np.load(S + '/' + n, mmap_mode='r')), np.float32) * 15872  # noqa: E731
r, r6 = pick('refc.npy'), pick('refc6.npy')
g = []
A = None
for f in fs:
    m = tifffile.memmap(f, mode='r')
    v = np.empty((H, W, 3), np.float32)
    for y in range(0, H, 288):
        v[y:y + 288] = np.asarray(m[2 * y:2 * (y + 288), :, :3], np.float32).reshape(288, 2, W, 2, 3).mean((1, 3))
    if A is None:
        q = v[::8, ::8].reshape(-1, 3)
        t = r[::8, ::8].ravel() / 15872
        k = (t > .002) & (t < .3)
        A = np.linalg.lstsq(q[k] / t[k, None], np.ones(k.sum()), rcond=None)[0]
    g.append(v @ A.astype(np.float32) * 15872)
br = band(r)
s, L = rms(br), blk(r)
noise = .3 * np.sqrt(.202 * L.clip(0) + .9)
E6 = rms(band(r6) - br) / np.maximum(s, 1e-9)
d = [band(v) for v in g]
e = [rms(v - br) / np.maximum(s, 1e-9) for v in d]
li = [blk(v) / np.maximum(L, 1e-3) - 1 for v in g]
lit = (L > 30) & (s > 1.5 * noise)
print('%s: colours to green %s' % (tag, np.round(A, 3)))
for name, k in (('detail under 4 %', lit & (s < .04 * L)), ('  of these the reference steady', lit & (s < .04 * L) & (E6 < .3)), ('detail 4 to 8 %', lit & (s >= .04 * L) & (s < .08 * L)), ('  of these the reference steady', lit & (s >= .04 * L) & (s < .08 * L) & (E6 < .3))):
    if k.sum() < 5:
        print('   %-32s %d blocks' % (name, k.sum()))
        continue
    print('   %-32s %5d blocks, light %.0f DN | E, medians: default %.3f, rule %.3f, floor %.3f | floor worse than the default by 0.1: %d, better: %d; rule worse %d, better %d; floor worse than the rule %d, better %d | light off %.1f, %.1f, %.1f %%' % (
        name, k.sum(), np.median(L[k]), *(np.median(v[k]) for v in e), (e[2] - e[0] > .1)[k].sum(), (e[0] - e[2] > .1)[k].sum(), (e[1] - e[0] > .1)[k].sum(), (e[0] - e[1] > .1)[k].sum(),
        (e[2] - e[1] > .1)[k].sum(), (e[1] - e[2] > .1)[k].sum(), *(100 * np.median(np.abs(v[k])) for v in li)))
fa = lit & (s < .08 * L) & (E6 < .5)
for name, z in (('worse than the default', e[2] - e[0]), ('worse than the rule', e[2] - e[1])):
    z = np.where(fa, z, -9)
    o = []
    for _ in range(5):
        y, x = np.unravel_index(z.argmax(), z.shape)
        o.append('%d,%d (E %.2f, %.2f, %.2f; %.0f DN, %.1f %%)' % (x * 32 + 16, y * 32 + 16, *(v[y, x] for v in e), L[y, x], 100 * s[y, x] / L[y, x]))
        z[max(y - 4, 0):y + 5, max(x - 4, 0):x + 5] = -9
    print('   floor most %s: %s' % (name, '; '.join(o)))
