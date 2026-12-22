"""Pass conditions place by place, from the reading of masters against refscan.py's reference.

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
print('\nA PLACE BY PLACE (reviewer definition: light over 0.6 of the pin, 48 px, sigma 2 half px), light over the DEFAULT, peak over 10')
big = peak >= 10
if not big.any(): print("  no place peaks over 10 x the pin: condition a cannot be tested on this stack")
for name, _ in arms[1:] if big.any() else []:
    r = save[name + ':g'][big] / save[d0 + ':g'][big]
    g = save[name + ':g'][big]
    print('  %-10s min %.3f median %.3f max %.3f; off the default by over 3 %%: %d of %d (lower %d, higher %d), by over 5 %%: %d, 10 %%: %d; under 0.9 of the raws %d; mean |log| over the raws %.4f, the default %.4f' % (
        name, r.min(), np.median(r), r.max(), (np.abs(r - 1) > .03).sum(), r.size, (r < .97).sum(), (r > 1.03).sum(), (np.abs(r - 1) > .05).sum(), (np.abs(r - 1) > .1).sum(),
        (g < .9).sum(), np.abs(np.log(g)).mean(), np.abs(np.log(save[d0 + ':g'][big])).mean()))
for k in np.flatnonzero(big):
    print('    (%d, %d) %d px peak %.1f: over the raws %s' % (2 * pos[k][1], 2 * pos[k][0], 4 * size[k], peak[k], ' '.join('%s %.3f' % (n, save[n + ':g'][k]) for n, _ in arms)))
print('B median light over the raws, peak under 2: ' + '; '.join('%s %.3f' % (n, np.median(save[n + ':g'][peak < 2])) for n, _ in arms))

# The lane's own reading: the other reference (detail alone), places cut at half of their own peak, sigma 1 half px.
alt = 'ref' if REF == 'refc' else 'refc'
o = np.load(SC / (alt + '.npy'))[1]
O = G(o, 1)
lab, ids = comps(O > 0.6, 12)
pk = ndi.maximum(O, lab, ids)
lut = np.zeros(lab.max() + 1, np.float32)
lut[ids] = pk
core = np.where(O > 0.5 * lut[lab], lab, 0)
own = {n: ndi.sum(G(C[1], 1), core, ids) / ndi.sum(O, core, ids) for n, C in arms}
print('OWN READING (reference %s, places cut at half their peak, sigma 1 half px): %d places' % (alt, len(ids)))
for lo, hi in ((.6, 1), (1, 2), (2, 5), (5, 10), (10, 1e9)):
    q = (pk >= lo) & (pk < hi)
    if q.any():
        print('  peak %4.1f to %4.1f, %3d places: ' % (lo, min(hi, 999), q.sum()) + '; '.join('%s %.3f, under 0.9: %d, off the default over 3 %%: %d' % (
            n, np.median(own[n][q]), (own[n][q] < .9).sum(), (np.abs(own[n][q] / own[d0][q] - 1) > .03).sum()) for n, _ in arms))
top12 = np.maximum(cv2.dilate(np.maximum(O, R), disc(6)), cv2.dilate(R6, disc(6)))
for n, C in arms:
    L = save[n]
    print('  own false light, over the brightest raws within 12 px by 10 %% and 0.02 of the pin: %-10s %6d px; largest excess %.3f' % (n, 4 * int((L > 1.1 * top12 + .02).sum()), float((L - top12).max())))

# The haze lane's two places: a smooth bright surface with little fine detail, and dark ground beside a bright thing.
smooth = (cv2.blur((G(ref[1], 1.5) - G(ref[1], 4)) ** 2, (9, 9)) ** .5 < 0.03 * R) & rep & (R > .75)
bright = cv2.distanceTransform((R < 1).astype(np.uint8), cv2.DIST_L2, 5) * 2
print('SMOOTH replaced surface (4 to 9 px structure under 3 %% of the light, over 0.75 of the pin): %d px' % (4 * smooth.sum()))
for n, _ in arms:
    if smooth.sum() > 50:
        print('  %-10s light over the raws median %.3f, 10 to 90 %% %.3f to %.3f' % (n, *np.percentile(save[n][smooth] / R[smooth], (50, 10, 90))))
print('GROUND beside a bright thing (raws under 0.03 of the pin everywhere within 6 px)')
hi3 = np.maximum(cv2.dilate(R, disc(3)), cv2.dilate(R6, disc(3)))
for lo, hi in ((2, 12), (12, 30), (30, 60), (60, 120)):
    q = (bright >= lo) & (bright < hi) & (hi3 < .03)
    if q.sum() > 50:
        print('  %3d to %3d px, %7d px: ' % (lo, hi, 4 * q.sum()) + '; '.join('%s mean %.5f 99 %% %.5f' % (n, save[n][q].mean(), np.percentile(save[n][q], 99)) for n, _ in arms))
    else:
        print('  %3d to %3d px: %d px, too few' % (lo, hi, 4 * q.sum()))
