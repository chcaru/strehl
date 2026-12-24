"""The torn wing, joined. After wing.py's lines. python mend.py

    field  = lay(M, from Sheet(V0, Vm), into Sheet(V2, V1))         the neighbouring field, veins and all
    field  = field * level(M / field, along the tear)                its light set to the light beside the tear
    under  = M * T   where the mended wing lies over the other wing    T measured where the real wing does the same
    out    = M outside the hole, field inside, under + field where the two wings cross
"""
import cv2
import numpy as np

from common import W, fit, label, marked, save, show
from strips import Sheet, even, lay, smooth, trace
from wing import HT, L, P, V0, V1, V2, WD, Vm, X, Y

G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)                                                     # noqa: E731
lum = P @ L
D, ok, s, t = lay(P, Sheet(V0, Vm, 40), Sheet(V2, V1, 40), WD, HT)
s, t = np.nan_to_num(s, nan=-99), np.nan_to_num(t, nan=9)
# the hole: dark, joined to a point inside it, within the sheet
ground = np.median(P[480:560, 1500:1700], (0, 1))
print('ground in the hole', ground, 'membrane beside', np.median(P[430:500, 1960:2020], (0, 1)))
dark = (G(lum, 2.5) < .45 * (ground @ L) + .55 * np.median(lum[430:500, 1960:2020])).astype(np.uint8)
dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
_, lab = cv2.connectedComponents(dark)
hole = (lab == lab[470, 1600]) & ok & (t > .0) & (t < 1.0) & (s > -40)
hole = cv2.morphologyEx(hole.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
# where the mended wing must lie over the other wing: from its margin down to the hole
yy, xx = np.mgrid[0:HT, 0:WD]
over = ok & (t > .02) & (t < .985) & (s > -36) & (yy < 285) & (hole == 0) & (xx < 1900)
# transmission of the membrane: the other wing's edge, seen bare and seen through the real wing
edge = lambda x0, x1: np.median(P[246:262, x0:x1].max(0) - np.minimum(P[205:225, x0:x1].mean(0), P[285:300, x0:x1].mean(0)), 0)      # noqa: E731
bare, seen = edge(1460, 1690), edge(1880, 2180)
T = np.clip(seen / bare, 0, 1)
print('the other wing edge, bare', bare, 'through the wing', seen, 'T', T)
# the light beside the tear against the donor's light at the same place
ring = cv2.dilate(hole, np.ones((71, 71), np.uint8)).astype(bool) & (cv2.dilate(hole, np.ones((17, 17), np.uint8)) == 0) & ok & (t > .05) & (t < .93) & (yy > 290)
near, own = np.median(P[ring], 0), np.median(D[hole > 0], 0)
gain = near / own * (np.median(P[ring] @ L) / np.median(D[ring] @ L)) / ((near @ L) / (own @ L))      # level at the tear, colour of the field
print('ring px', int(ring.sum()), 'gain', gain)
F = D * gain
# no glint is drawn: coloured flashes of the donor are filled from further along the same sheet, at the shift that fits their rim best
hot = np.zeros((HT, WD), np.uint8)                            # the two flashes, named by hand (working rectangle px)
cv2.ellipse(hot, (1582, 300), (48, 62), -25, 0, 360, 1, -1)
cv2.ellipse(hot, (1848, 440), (118, 74), 25, 0, 360, 1, -1)
hot[~ok] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats(hot)
donor, hole_sheet = Sheet(V0, Vm, 40), Sheet(V2, V1, 40)
for i in range(1, n):
    m = (lab == i).astype(np.uint8)
    if st[i, 4] < 300 or not (m & (hole | over)).any():
        continue
    rim = (cv2.dilate(m, np.ones((21, 21), np.uint8)) & (hot == 0) & ok).astype(bool)
    if rim.sum() < 50:
        continue
    best = None
    for ds in range(-260, 420, 7):
        for dt in (-.35, -.25, -.15, -.06, 0, .06, .15, .25, .35):
            if abs(ds) < 60 and abs(dt) < .2:
                continue
            q = donor.at(s[rim][::7] + ds, t[rim][::7] + dt).astype(np.float32)
            w = cv2.remap(P, q[None, :, 0], q[None, :, 1], cv2.INTER_LINEAR)[0] * gain
            inside = donor.at(s[m > 0][::31] + ds, t[m > 0][::31] + dt).astype(np.float32)
            z = cv2.remap(P, inside[None, :, 0], inside[None, :, 1], cv2.INTER_LINEAR)[0] * gain
            if (s[m > 0].min() + ds < -10) or (t[m > 0].min() + dt < -.05) or (t[m > 0].max() + dt > 1.05):
                continue
            c = np.abs(np.log(np.maximum(w + .003, 1e-4) / np.maximum(F[rim][::7] + .003, 1e-4))).mean() + 4 * np.mean((z.max(1) - z.min(1)) > .010)
            if best is None or c < best[0]:
                best = (c, ds, dt)
    print('  s %.0f..%.0f t %.2f..%.2f' % (s[m > 0].min(), s[m > 0].max(), t[m > 0].min(), t[m > 0].max()))
    if best is None:
        print('flash', i, 'no shift fits')
        continue
    q = donor.at(np.where(m, s + best[1], 0), np.where(m, t + best[2], 0)).astype(np.float32)
    w = cv2.remap(P, q[..., 0], q[..., 1], cv2.INTER_CUBIC) * gain
    r2 = (cv2.dilate(m, np.ones((41, 41), np.uint8)) & (hot == 0) & ok).astype(bool)
    w = w * np.median(F[r2], 0) / np.median(w[m > 0], 0)                # its light set to the light round the flash
    k = np.clip(G(m.astype(np.float32), 6) * 2 - .9, 0, 1)[..., None] * m[..., None]
    F = F * (1 - k) + w * k
    print('flash', i, 'px', int(st[i, 4]), 'filled from along %+d, across %+.2f, misfit %.2f' % (best[1], best[2], best[0]))
floor = np.percentile(F[ring], 2, 0)
# is there membrane at all in the donor here (its own margin is ragged)
fl = F @ L
sheet = np.clip((G(fl, 4) - .0062) / .003, 0, 1)
sheet = np.maximum(sheet, np.clip((s - 2) / 8, 0, 1))
a = G(cv2.dilate(hole, np.ones((9, 9), np.uint8)).astype(np.float32), 2.5)[..., None]
b = (G(over.astype(np.float32), 1.5) * sheet)[..., None] * (1 - a)
out = P * (1 - a) + F * a
out = out * (1 - b) + (out * T + np.maximum(F - floor, 0)) * b
share = np.clip((a + b)[..., 0], 0, 1) * (sheet > .2)
# the cells are closed: one captured cross wall, laid along the tear through both stumps and the end of the drawn vein
wall = trace(lum, np.array([(1365, 292), (1356, 350), (1343, 408)], float) + (3800 - X, 3200 - Y), reach=8, sm=6)
path = smooth(even(np.array([(923, 384), (931, 412), (935, 436), (940, 466), (941, 497)], float) + (1000, 60)), 6)
off = lambda p, d: p + d * np.stack([-np.gradient(p[:, 1]), np.gradient(p[:, 0])], 1)              # noqa: E731
long = lambda p, n: np.stack([np.interp(np.linspace(0, len(p) - 1, n), np.arange(len(p)), p[:, i]) for i in (0, 1)], 1)      # noqa: E731
wall = long(wall, len(path))
N, on, ns, nt = lay(P, Sheet(off(wall, -11), off(wall, 11)), Sheet(off(path, -11), off(path, 11)), WD, HT)
c = np.where(on, np.clip((.5 - np.abs(np.nan_to_num(nt, nan=9) - .5)) / .28, 0, 1), 0).astype(np.float32)[..., None]
out = out * (1 - c) + N * c
share = np.maximum(share, c[..., 0])
print('wall', len(wall), 'px; share laid', int((c > .5).sum()))
np.savez(W / 'mend.npz', out=out, share=share, hole=hole)
v = lambda q: show(q, .2)                                                                           # noqa: E731
save(W / 'look/mend-hot.png', (hot * 255)[60:960, 1000:2400])
y0, y1, x0, x1 = 60, 960, 1000, 2400
save(W / 'look/mend-after.png', v(out)[y0:y1, x0:x1])
save(W / 'look/mend-before.png', v(P)[y0:y1, x0:x1])
save(W / 'look/mend-marked.png', marked(v(out), share)[y0:y1, x0:x1])
