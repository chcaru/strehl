"""One subject after the restoration: the unset master beside the rule's, whole picture.

    python -B after.py <tag> <unset master> <rule master> <rule dump folder> <out json>        3 to 5 GB: under locked.py

Parts: 1 colour weights (camera green from the master's colours, fitted on mid-tone px against the device's own finish);  2 the review's judge on the device's finish
(before the restoration, that is what its sharp planes are);  3 light over the raws at the review's places and by class;  4 false light and light lost, whole picture, the
review's limits;  5 the dark line round bright things (the glint lane's line.py criterion, for every bright thing of the picture; on the beetle it must give line.py's own figures);
6 px at or under 0;  7 weak texture: the window of 400 px where blocks of 1.4 to 2 noise floors that the default holds lose most.
Raws: the glint review's reference scans (refscan.py), green in parts of the pin, half size.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.dont_write_bytecode = True
REV = pathlib.Path(__file__).resolve().parents[5] / 'qf-review-haze/experiments/quality-fixes-2026-12-18/reviews/qf-haze/scripts'
SCANS = [pathlib.Path('C:/strehl-scratch/impl/qf-review-flakeline/scans'), pathlib.Path('C:/strehl-scratch/impl/qf-review-haze/b/scan')]
tag, off, on, dump, out = sys.argv[1:]
W, H, PIN = 4752, 3168, 15872.
PLACES = {'dfly': [(9304, 1872), (6390, 1472), (2678, 2856), (7976, 1062), (5950, 2788), (6772, 1247), (7819, 1412)], 'ggs': [(4544, 2464), (4848, 4552), (5354, 4773)],
          'gs': [(3888, 5136), (4590, 3750), (2740, 4512)], 'jav': [(3280, 5100), (2134, 1046)]}
res = {}
half = lambda f: np.asarray(tifffile.memmap(f, mode='r')[..., :3]).reshape(H, 2, W, 2, 3).mean((1, 3), dtype=np.float32)  # noqa: E731
G = lambda a, s=2: cv2.GaussianBlur(a, (0, 0), s)  # noqa: E731

# 1
fin = sorted(pathlib.Path(dump).glob('finish?-%dx%d.f32' % (W, H)))[-1]
fold = np.memmap(fin, np.float32, 'r', shape=(12, H, W))
dev = .5 * (np.array(fold[1]) + np.array(fold[2]))
m0, m1 = half(off), half(on)
g3 = G(dev, 3)
ok = (g3 > 60) & (g3 < 3000)
A = np.linalg.lstsq(np.stack([G(m1[..., c], 3)[ok][::23] for c in range(3)], 1), g3[ok][::23] / PIN, rcond=None)[0].astype(np.float32)
fit = np.stack([G(m1[..., c], 3)[ok][::23] for c in range(3)], 1) @ A / (g3[ok][::23] / PIN)
print('%s: camera green in parts of the pin = master x %s; the fit over the device: median %.4f, 5 to 95 %% %.3f to %.3f' % (tag, A.round(4).tolist(), np.median(fit), *np.percentile(fit, (5, 95))))
L0, L1 = m0 @ A, m1 @ A

# 2
if tag != 'jav':
    sys.path.insert(0, str(REV))
    import stageb as S
    T = []
    for r, (x, y, w, h) in enumerate(S.RECTS[tag]):
        z = dict(np.load(S.B / 'out' / ('%s%d.npz' % (tag, r))))
        k, e, f = S.Judge(tag, r)(dev[y:y + h, x:x + w].copy())
        T.append({**{n: z[n] for n in ('k default', 'e default', 'f default', 'e slots', 'f slots', 'sig', 'bright_px', 'ev_sharp', 'animal', 'bx', 'by', 'L')}, 'use': z['tex'] & z['inner'], 'e': e, 'f': f})
    P = {n: np.concatenate([t[n].ravel() for t in T]) for n in T[0]}
    for n, k in (('at risk, no bright px', P['use'] & (P['bright_px'] == 0) & (P['k default'] < .6)), ('lost', P['use'] & (P['k default'] < .3)), ('held', P['use'] & (P['k default'] > .8)),
                 ('weak, 1.4 to 2 floors, held', P['use'] & (P['k default'] > .8) & (P['ev_sharp'] >= 1.4) & (P['ev_sharp'] < 2)), ('weak, under 1.4 floors', P['use'] & (P['ev_sharp'] < 1.4))):
        v = {a: (float(np.median(P['e' + b][k])), float(np.median(np.abs(P['f' + b][k])))) for a, b in (('default', ' default'), ('replay', ' slots'), ('device', ''))}
        res['judge ' + n] = dict(blocks=int(k.sum()), **v)
        print('   %-28s %5d blocks | E default %.3f, replay %.3f, DEVICE %.3f | light off %.1f, %.1f, %.1f %%' % (n, k.sum(), *(v[a][0] for a in v), *(100 * v[a][1] for a in v)))
    # 7
    k = P['use'] & (P['k default'] > .8) & (P['ev_sharp'] >= 1.4) & (P['ev_sharp'] < 2) & (P['bright_px'] == 0)
    d = P['e'] - P['e default']
    o = sorted(((float(np.median(d[q])), int(q.sum()), int(x), int(y)) for x, y in set(zip(P['bx'][k] // 192 * 192, P['by'][k] // 192 * 192)) for q in [k & (P['bx'] >= x) & (P['bx'] < x + 400) & (P['by'] >= y) & (P['by'] < y + 400)] if q.sum() >= 8), reverse=True)
    res['weak windows'] = o[:6]
    print('   weak texture that the default holds, windows of 400 px, change of E in the median (blocks) at x,y: ' + '; '.join('%+.3f (%d) %d,%d' % q for q in o[:4]) + ' | best %+.3f (%d) %d,%d' % (o[-1] if o else (0, 0, 0, 0)))

# 3
sc = next((s / tag for s in SCANS if (s / tag / 'refc.npy').exists()), None)
if sc is None:
    print('no reference scan for', tag)
else:
    R = G(np.asarray(np.load(sc / 'refc.npy', mmap_mode='r')[1], np.float32))
    r6 = np.load(sc / 'refc6.npy', mmap_mode='r')
    R6 = G(np.asarray(r6 if r6.ndim == 2 else r6[1], np.float32))
    B0, B1 = G(L0), G(L1)
    for x, y in PLACES[tag]:
        c = np.s_[y // 2 - 48:y // 2 + 48, x // 2 - 48:x // 2 + 48]
        k = R[c] > .5
        s = [[float(np.median(b[c][k] / R[c][k])), float(b[c][k].sum() / R[c][k].sum())] if k.any() else None for b in (B0, B1)]
        pk = [float(b[y // 2 - 8:y // 2 + 8, x // 2 - 8:x // 2 + 8].mean()) for b in (R, B0, B1)]
        res['place %d,%d' % (x, y)] = dict(over_half=s, middle16=pk)
        print('   place %d,%d: %5d px over half the pin, light over the raws median and sum: default %s, rule %s | middle 32 px in DN: raws %.0f, default %.0f, rule %.0f' % (x, y, k.sum(), *(['%.3f %.3f' % tuple(q) if q else 'none' for q in s]), *(PIN * v for v in pk)))
    for lo, hi in ((.3, .75), (.75, 1.5), (1.5, 2.5), (2.5, 5), (5, 10), (10, 99)):
        k = (R >= lo) & (R < hi)
        if k.sum() > 50:
            v = [float(np.median(b[k] / R[k])) for b in (B0, B1)]
            res['class %g-%g' % (lo, hi)] = [int(k.sum()), *v]
            print('   raws %g to %g times the pin: %d px, light over the raws, median: default %.3f, rule %.3f' % (lo, hi, k.sum(), *v))
    # 4
    el = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * q + 1, 2 * q + 1))  # noqa: E731
    hiR, loR = np.maximum(cv2.dilate(R, el(3)), cv2.dilate(R6, el(3))), cv2.erode(R, el(3))
    for n, k in (('false light new with the rule', (B1 > hiR + .03) & (B1 > B0 + .03)), ('false light of the default gone', (B0 > hiR + .03) & (B0 > B1 + .03)),
                 ('light lost with the rule', (B1 < .9 * loR) & (B1 < .97 * B0) & (loR > .1)), ('light back', (B0 < .9 * loR) & (B0 < .97 * B1) & (loR > .1))):
        lab, c = ndi.label(k, np.ones((3, 3)))
        a = np.bincount(lab.ravel(), minlength=c + 1)[1:]
        i = np.argsort(-a)[:8]
        ce = ndi.center_of_mass(k, lab, i + 1) if c else []
        big = [(int(2 * q[1]), int(2 * q[0]), int(4 * a[j]), int(PIN * hiR[int(q[0]), int(q[1])]), int(PIN * B0[int(q[0]), int(q[1])]), int(PIN * B1[int(q[0]), int(q[1])])) for q, j in zip(ce, i) if a[j] >= 6]
        res[n] = [int(4 * a[a >= 6].sum()), big]
        print('   %s: %d picture px in parts of 6 or more; largest x,y (px; raws, default, rule in DN): %s' % (n, 4 * a[a >= 6].sum(), '; '.join('%d,%d (%d; %d, %d, %d)' % q for q in big)))
del m0, m1, L0, L1

# 5
g = [np.asarray(tifffile.memmap(f, mode='r')[..., :3]).astype(np.float32) @ A for f in (off, on)]
lim = .15 / 1.1546          # line.py's 0.15 and 0.004 of white; the pin is 1.1546 of white in the master
m = G(.5 * (g[0] + g[1]), .7) > lim
n, lab, st, ce = cv2.connectedComponentsWithStats(m.astype(np.uint8))
keep = (st[:, 4] >= 150) & (st[:, 4] < 60000)
keep[0] = 0
t = np.arange(0, 10.01, .5)
S5 = np.zeros((2, 3))
by = []
for i in np.flatnonzero(keep):
    x, y, w, h = st[i, :4]
    a, b, c, d_ = max(x - 14, 0), max(y - 14, 0), min(x + w + 14, 2 * W), min(y + h + 14, 2 * H)
    q = ndi.binary_fill_holes(lab[b:d_, a:c] == i)
    d = (ndi.distance_transform_edt(~q) - ndi.distance_transform_edt(q) + np.where(q, .5, -.5))
    gy, gx = np.gradient(ndi.gaussian_filter(d, 1.5))
    s = np.hypot(gx, gy) + 1e-9
    ys, xs = np.nonzero((d > 0) & (d < 1.2))
    pr = [np.stack([ndi.map_coordinates(v[b:d_, a:c], [ys + u * (gy / s)[ys, xs], xs + u * (gx / s)[ys, xs]], order=1, mode='nearest') for u in t], 1) for v in g]
    use = np.maximum(pr[0][:, 12:].min(1), pr[1][:, 12:].min(1)) < .5 * lim      # dark beside it in both, so a line would be one
    if use.sum() < 20:
        continue
    row = [int(use.sum())]
    for z, p in enumerate(pr):
        p = p[use]
        dip = np.zeros(len(p), bool)
        for j in range(1, 13):
            dip |= (p[:, j] <= p[:, :j + 1].min(1) + 1e-9) & (p[:, j + 1:j + 7].max(1) > 1.15 * p[:, j]) & (p[:, j + 1:j + 7].max(1) > p[:, j] + .0035)
        row.append(int(dip.sum()))
    by.append((*row, int(ce[i][0]), int(ce[i][1]), int(st[i, 4])))
by = np.array(by) if by else np.zeros((0, 6), int)
if len(by):
    s = by.sum(0)
    print('   dark line round %d bright things with dark beside them: outline %d px, default %.1f %%, rule %.1f %%' % (len(by), s[0], 100 * s[1] / s[0], 100 * s[2] / s[0]))
    big = by[np.argsort(-by[:, 0])[:6]]
    print('      the longest outlines x,y (outline px: default, rule): ' + '; '.join('%d,%d (%d: %.0f %%, %.0f %%)' % (r[3], r[4], r[0], 100 * r[1] / r[0], 100 * r[2] / r[0]) for r in big))
    w = by[np.argsort(by[:, 1] - by[:, 2])[:4]]
    print('      worse with the rule by most: ' + '; '.join('%d,%d (%d: %.0f %%, %.0f %%)' % (r[3], r[4], r[0], 100 * r[1] / r[0], 100 * r[2] / r[0]) for r in w))
    res['outline'] = dict(things=len(by), px=int(s[0]), default=int(s[1]), rule=int(s[2]), longest=big.tolist(), worse=w.tolist())
del g
# 6
z = [np.asarray(tifffile.memmap(f, mode='r')[..., :3]) <= 0 for f in (off, on)]
res['px at or under 0'] = [[int(v.any(-1).sum()), int(v.all(-1).sum())] for v in z]
print('   px of the master with a colour at or under 0, all three: default %d, %d; rule %d, %d' % (*res['px at or under 0'][0], *res['px at or under 0'][1]))
json.dump(res, open(out, 'w'), indent=1, default=float)
