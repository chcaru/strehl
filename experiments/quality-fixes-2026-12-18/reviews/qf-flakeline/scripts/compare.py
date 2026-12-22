"""Whole-frame reading of masters against refscan.py's reference.

    python compare.py <scan folder> <default master> <arm master> [<arm master> ...]        (under the lock)

All levels are camera green over the base exposure's pin, at half size, smoothed by sigma 2 half pixels (4 px).
The camera-to-master matrix is fitted here on the default master, only where no exposure comes near the pin.
Coordinates printed are full-size picture pixels.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

cv2.setNumThreads(6)
np.set_printoptions(precision=4, suppress=True, linewidth=200)
SC = pathlib.Path(sys.argv[1])
MS = [pathlib.Path(a) for a in sys.argv[2:]]
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)


def half(path):
    a = tifffile.memmap(path, mode='r')
    H, W = a.shape[0] // 2, a.shape[1] // 2
    out = np.empty((3, H, W), np.float32)
    for y in range(0, H, 256):
        b = np.asarray(a[2 * y:2 * min(y + 256, H), :2 * W]).astype(np.float32)
        b = (b[0::2, 0::2] + b[1::2, 0::2] + b[0::2, 1::2] + b[1::2, 1::2]) / 4
        out[:, y:y + b.shape[0]] = b.transpose(2, 0, 1)
    return out


REF = 'refc'
if MS[0].name in ('ref', 'refc'):      # which reference leads: detail over light (default) or detail alone
    REF = MS.pop(0).name
ref, ref6, idx, top, low, trig = (np.load(SC / (n + '.npy')) for n in (REF, REF + '6', 'cidx' if REF == 'refc' else 'idx', 'top', 'low', 'trig'))
ref6 = ref6 if ref6.ndim == 2 else ref6[1]
print('reference', REF)
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
hot = cv2.dilate(trig, disc(4))            # 8 px window, as the engine's
rep = (hot > 0.75)                         # replaced or blended in some plane
dist = cv2.distanceTransform((~rep).astype(np.uint8), cv2.DIST_L2, 5) * 2   # full-size px from the replaced area
dh = half(MS[0])
sm_ref = np.stack([G(c, 2) for c in ref])
sm_d = np.stack([G(c, 2) for c in dh])
R, R6 = sm_ref[1], G(ref6, 2)
mid = (dist > 80) & (R > 0.03) & (R < 0.5) & (np.abs(R - R6) < 0.05 * R)
rng = np.random.default_rng(5)
at = np.flatnonzero(mid)
at = rng.choice(at, min(400000, at.size), replace=False)
Mx, Ry = sm_d.reshape(3, -1)[:, at].T.astype(float), sm_ref.reshape(3, -1)[:, at].T.astype(float)
keep = np.ones(len(at), bool)
for _ in range(6):
    A = np.linalg.lstsq(Mx[keep] / Ry[keep, 1:2], Ry[keep] / Ry[keep, 1:2], rcond=None)[0].T
    err = np.abs((Mx @ A.T)[:, 1] / Ry[:, 1] - 1)
    keep = err < 3 * np.median(err)
print('master to camera, fitted on %d points; rows R G B\n%s' % (keep.sum(), A), 'median error %.4f' % np.median(err))
cam = lambda m: np.tensordot(A.astype(np.float32), m, 1)


def comps(mask, area):
    lab, n = ndi.label(mask)
    if not n:
        return lab, np.zeros(0, int)
    size = np.bincount(lab.ravel(), minlength=n + 1)
    return lab, np.array([i for i in range(1, n + 1) if size[i] >= area])


D = cam(dh)
LD = G(D[1], 2)
hp = lambda q: G(q, 1) - G(q, 3)
a, b = hp(D[1]), hp(ref[1])
ok = (R > 0.05) & (dist > 20)
sc = {(dx, dy): np.corrcoef(a[ok], np.roll(b, (dy, dx), (0, 1))[ok])[0, 1] for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
print('grid check, fine detail correlation by shift of half pixels:', {k: round(float(v), 3) for k, v in sc.items()})
print('replaced area %.3f %% of the picture; light over 0.75 of the pin %.3f %%, over the pin %.3f %%, over 4 x %.4f %%' % tuple(
    100 * float(q.mean()) for q in (rep, R > 0.75, R > 1, R > 4)))

# The null and the plant, before any arm is read: unreplaced patches of middling light, and the same with 16 % taken away.
nl, ni = comps((R > (0.25 if ((R > 0.25) & (dist > 24)).sum() > 20000 else 0.06)) & (R < 0.55) & (dist > 24), 60)
ni = rng.choice(ni, min(400, len(ni)), replace=False)
take = np.isin(nl, ni)
soft = cv2.dilate(take.astype(np.float32), disc(6))
PL = G(D[1] * (1 - 0.16 * soft), 2)
rat = lambda L, lab, ids: ndi.sum(L, lab, ids) / ndi.sum(R, lab, ids)
for n, L in (('null', LD), ('planted loss of 16 %', PL)):
    v = rat(L, nl, ni)
    print('%-22s %d patches: light over the raws, median %.3f, 10 to 90 %% %.3f to %.3f; under 0.92: %.0f %%' % (
        n, len(v), *np.percentile(v, (50, 10, 90)), 100 * (v < 0.92).mean()))

arms = [(MS[0].parent.name, D)] + [(m.parent.name, cam(half(m))) for m in MS[1:]]
glint, gi = comps((R > 0.6) & (R6 > 0.3), 12)
size = np.bincount(glint.ravel())[gi]
peak = ndi.maximum(R, glint, gi)
pos = ndi.maximum_position(R, glint, gi)
print('bright places (light over 0.6 of the pin, 48 px or more): %d; peak over the pin median %.2f, largest %.1f' % (
    len(gi), np.median(peak), peak.max()))
bins = [(0.3, 0.5), (0.5, 0.75), (0.75, 1), (1, 1.5), (1.5, 2.5), (2.5, 5), (5, 10), (10, 1e9)]
save = {}
for name, C in arms:
    L = G(C[1], 2)
    save[name] = L
    print('\n== %s' % name)
    for lo, hi in bins:
        q = (R >= lo) & (R < hi) & (rep if lo >= 0.5 else True)
        q6 = (R6 >= lo) & (R6 < hi) & (rep if lo >= 0.5 else True)
        if q.sum() < 50:
            continue
        v, v6 = L[q] / R[q], L[q6] / R6[q6]
        print('  light %5.2f to %5.2f of the pin, %8d px: over the raws median %.3f, 10 to 90 %% %.3f to %.3f, sum %.3f; '
              'under 0.85 %4.1f %%, over 1.15 %4.1f %%; second reference median %.3f, sum %.3f' % (
                  lo, min(hi, 999), 4 * q.sum(), *np.percentile(v, (50, 10, 90)), L[q].sum() / R[q].sum(),
                  100 * (v < .85).mean(), 100 * (v > 1.15).mean(), np.median(v6), L[q6].sum() / R6[q6].sum()))
    for lo, hi in ((0, 1), (1, 12), (12, 60), (60, 1e9)):
        q = (dist >= lo) & (dist < hi) & (R > 0.03)
        print('  %3.0f to %4.0f px from the replaced area: mean |error| over the raws %.4f of the pin, share over 1.25 x %.2f %%' % (
            lo, min(hi, 9999), np.abs(L[q] - R[q]).mean(), 100 * (L[q] > 1.25 * R[q] + 0.01).mean()))
    g = rat(L, glint, gi)
    print('  bright places: light over the raws median %.3f, 10 to 90 %% %.3f to %.3f; under 0.9: %d, over 1.1: %d of %d' % (
        *np.percentile(g, (50, 10, 90)), (g < .9).sum(), (g > 1.1).sum(), len(g)))
    save[name + ':g'] = g
    ch = lambda q: q / np.maximum(q.sum(0), 1e-6)
    s1, r1 = np.stack([G(c, 1) for c in C]), np.stack([G(c, 1) for c in ref])
    dc = np.abs(ch(s1) - ch(r1)).max(0)
    near = (R > 0.2) & rep
    print('  colour, inside the replaced area over 0.2 of the pin: share more than 0.06 / 0.12 off the raws %.2f / %.2f %%' % (
        100 * (dc[near] > .06).mean(), 100 * (dc[near] > .12).mean()))
    save[name + ':c'] = np.where(near, dc, 0)

d0 = arms[0][0]
hiR = np.maximum(cv2.dilate(R, disc(3)), cv2.dilate(R6, disc(3)))    # the raws' light anywhere within 6 px
loR = cv2.erode(R, disc(3))
for name, _ in arms[1:]:
    L = save[name]
    print('\n== %s against %s' % (name, d0))
    ch = np.abs(L - save[d0])
    for lo in (0, 1, 12, 30, 60, 120):
        q = dist >= lo
        print('  from %3d px on: largest change %.5f of the pin, 99.9 %% %.6f' % (lo, ch[q].max(), np.percentile(ch[q][::7], 99.9)))
    g0, g1 = save[d0 + ':g'], save[name + ':g']
    e0, e1 = np.abs(np.log(np.maximum(g0, 1e-3))), np.abs(np.log(np.maximum(g1, 1e-3)))
    print('  bright places nearer the raws by over 3 %%: %d; further by over 3 %%: %d; median change x %.3f' % (
        (e0 - e1 > .03).sum(), (e1 - e0 > .03).sum(), np.median(g1 / g0)))
    print('  by the peak of the place, parts of the pin:')
    for lo, hi in ((.6, 1), (1, 2), (2, 5), (5, 10), (10, 1e9)):
        q = (peak >= lo) & (peak < hi)
        if q.any():
            tot = lambda g: float((g * ndi.sum(R, glint, gi))[q].sum() / ndi.sum(R, glint, gi)[q].sum())
            print('    %4.1f to %4.1f: %4d places; nearer by over 3 %% %4d, further %4d; light over the raws, median %.3f -> %.3f, summed %.3f -> %.3f; under 0.9 %d -> %d, over 1.1 %d -> %d' % (
                lo, min(hi, 999), q.sum(), (e0 - e1 > .03)[q].sum(), (e1 - e0 > .03)[q].sum(), np.median(g0[q]), np.median(g1[q]),
                tot(g0), tot(g1), (g0[q] < .9).sum(), (g1[q] < .9).sum(), (g0[q] > 1.1).sum(), (g1[q] > 1.1).sum()))
    for t, o in (('most gained', np.argsort(-(e0 - e1) * np.sqrt(size))), ('most harmed', np.argsort(-(e1 - e0) * np.sqrt(size)))):
        print('  %s: ' % t + '; '.join('(%d, %d) %d px peak %.1f: %.2f -> %.2f' % (
            2 * pos[i][1], 2 * pos[i][0], 4 * size[i], peak[i], g0[i], g1[i]) for i in o[:14]))
    for t, m in (('false light (over the brightest raws within 6 px by 0.03 of the pin and 0.03 over the default)',
                  (L > hiR + .03) & (L > save[d0] + .03)),
                 ('false light of the default, gone with the arm', (save[d0] > hiR + .03) & (save[d0] > L + .03)),
                 ('light lost (under the darkest raws within 6 px by 10 % and 3 % under the default)',
                  (L < .9 * loR) & (L < .97 * save[d0]) & (loR > .1)),
                 ('light lost by the default, back with the arm', (save[d0] < .9 * loR) & (save[d0] < .97 * L) & (loR > .1)),
                 ('false colour (0.12 off the raws, 0.05 worse than the default)',
                  (save[name + ':c'] > .12) & (save[name + ':c'] > save[d0 + ':c'] + .05)),
                 ('false colour of the default, gone with the arm',
                  (save[d0 + ':c'] > .12) & (save[d0 + ':c'] > save[name + ':c'] + .05))):
        lab, ids = comps(m, 6)
        s = ndi.sum(np.abs(L - save[d0]), lab, ids) if len(ids) else []
        c = ndi.center_of_mass(m, lab, ids) if len(ids) else []
        a = np.bincount(lab.ravel())[ids] if len(ids) else []
        o = np.argsort(-np.asarray(s))[:10] if len(ids) else []
        print('  %s: %d px in all, %d places of 24 px or more: %s' % (t, 4 * m.sum(), len(ids), '; '.join(
            '(%d, %d) %d px' % (2 * c[i][1], 2 * c[i][0], 4 * a[i]) for i in o)))

# Noise: full-size fine band where the raws are smooth, by distance from the replaced area.
flat = cv2.blur((G(ref[1], 1.5) - G(ref[1], 4)) ** 2, (9, 9)) ** .5 < 0.02 * R + 0.002
print()
for m in MS:
    a = tifffile.memmap(m, mode='r')
    fine = np.empty(R.shape, np.float32)
    for y in range(0, R.shape[0], 256):
        y1 = min(y + 256, R.shape[0])
        p0, p1 = max(2 * y - 16, 0), min(2 * y1 + 16, a.shape[0])
        q = np.asarray(a[p0:p1, :2 * R.shape[1]]).astype(np.float32) @ A[1].astype(np.float32)
        f = (q - G(q, 1.2)) ** 2
        f = f[2 * y - p0:2 * y - p0 + 2 * (y1 - y)]
        fine[y:y1] = (f[0::2, 0::2] + f[1::2, 0::2] + f[0::2, 1::2] + f[1::2, 1::2]) / 4
    row = []
    for lo, hi in ((0, 1), (1, 12), (12, 60), (60, 1e9)):
        q = flat & (dist >= lo) & (dist < hi) & (R > .05)
        row.append('%.5f (%d)' % (np.sqrt(np.median(cv2.blur(fine, (7, 7))[q] / R[q])) if q.sum() > 100 else np.nan, q.sum()))
    print('fine grain over root light where the raws are smooth, %-12s inside, 1 to 12, 12 to 60, over 60 px: %s' % (m.parent.name, ', '.join(row)))
