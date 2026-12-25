"""Where on the scarab's ground the change of line 5 sits: few pixels or all?"""
import sys; sys.path.insert(0, 'G:/strehl-work/tb-review-s1b/py/new'); from common import *
from scipy import ndimage as nd; import cv2
L = pathlib.Path('G:/strehl-work/qf-pitdiscs/r2/run') / W / 'out'; A = np.load(O / 'my-rule.npy'); f = nd.gaussian_filter(A[..., 1].astype(float), 6); lab, n = nd.label(f < 12); sz = nd.sum(f < 12, lab, range(1, n + 1)); g = lab == 1 + int(np.argmax(sz)); inn = np.zeros_like(g); inn[32:-32, 32:-32] = True; d = nd.distance_transform_edt(g); g &= inn; ims = [A]
for q, p in (('cure 2', O / 'v-c2.npy'), ('one-pass', O / 'v-one4.npy'), ('U1', L / 'v-U1.npy')):
    v = np.load(p); ims.append(v); c = (v - A)[..., 1]; k = np.abs(c) > 1; k2 = g & k; lab2, n2 = nd.label(nd.binary_dilation(k2, iterations=4)); s = nd.sum(k2, lab2, range(1, n2 + 1)); o = np.argsort(-s)[:4]; top = [(int(x) + X0, int(y) + Y0, int(s[i]), 'px, mean change %.1f DN, distance to the edge %.0f' % (c[(lab2 == i + 1) & k2].mean(), d[(lab2 == i + 1) & k2].mean())) for i in o for y, x in [nd.center_of_mass(lab2 == i + 1)]]
    print(W, q, 'ground px changed by over 1 DN: %.2f %%; over 5 DN %.2f %%; median change over the ground %.3f; share of the whole change in those over 1 DN %.2f' % (100 * k[g].mean(), 100 * (np.abs(c) > 5)[g].mean(), np.median(c[g]), c[k2].sum() / c[g].sum())); print('     largest patches', top)
    if q == 'U1': at = top
R_ = []
for x, y, *_ in at[:3]:
    i, j = int(np.clip(y - Y0, 50, A.shape[0] - 50)), int(np.clip(x - X0, 50, A.shape[1] - 50)); R_ += [np.concatenate([np.concatenate([(np.sqrt(np.clip(v[i - 50:i + 50, j - 50:j + 50] * [2, 1, 1.6] / 80, 0, 1)) * 255).astype(np.uint8).repeat(4, 0).repeat(4, 1), np.full((400, 8, 3), 110, np.uint8)], 1) for v in ims], 1), np.full((8, 1632, 3), 110, np.uint8)]
cv2.imwrite(str(H / f'run/{W}-ground-places.png'), np.concatenate(R_)[..., ::-1])
for q, p in (('cure 2', O / 'v-c2.npy'), ('one-pass', O / 'v-one4.npy'), ('U1', L / 'v-U1.npy'), ('U3', L / 'v-U3.npy')):
    v = np.load(p); c = v - A; m = g & (d <= 64); print(W, q, 'within 64 px of the edge, mean change red, green, blue: %.2f %.2f %.2f; today %.1f %.1f %.1f; px whose blue moves by over 1 DN %.2f' % (*c[m].mean(0), *A[m].mean(0), (np.abs(c[..., 2]) > 1)[m].mean()), '| rings by colour', [tuple(round(float(t), 2) for t in c[x].mean(0)) for a, b in ((0, 8), (8, 16), (16, 32), (32, 64)) for x in [g & (d > a) & (d <= b)]])
