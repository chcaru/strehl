"""Flat green patches and red crescents of the merge, found by one rule in both masters. python count_faults.py OLD NEW
The rule of showpiece.faults, whole animal. A patch is green, 7 DN or more, and without texture; it can be fooled by smooth real shell."""
import sys, cv2, numpy as np
from grade import haze, norm, g, ss, disc
from where import W
from hand import SHIELD
H, Wd = 9504, 6336
def find(name):
    M = np.load(W + 'm/' + name + '/up.npy', mmap_mode='r'); P = np.zeros((H, Wd), np.uint8); R = P.copy(); T = np.zeros((H, Wd), np.float32)
    for y in range(0, H, 792):
        a, b = max(y - 40, 0), min(y + 832, H); v = haze(np.asarray(M[a:b]) * np.float32(14848), 1.); n = norm(v); l = np.log2(n + 3)
        rough = g(np.abs(l - g(l, 2.5)), 5); r = np.stack([g(v[..., i], 2) for i in range(3)], -1)
        green = ss(r[..., 1] / np.maximum(r[..., 0], 1.5), 1.6, 2.4) * ss(r[..., 1], 7, 14)
        p = ((1 - ss(rough, .07, .16)) * green * (n < 200) > .45); q = (np.minimum(r[..., 0], r[..., 2]) / np.maximum(r[..., 1], 1.5) > 1.25) & (n > 3)
        s = np.s_[y - a:y - a + min(792, H - y)]; P[y:y + 792] = p[s]; R[y:y + 792] = q[s]; T[y:y + 792] = np.abs(l - g(l, 2.5))[s]
    return P, R, T
if __name__ == '__main__':
    old, new = sys.argv[1:3]; m = cv2.resize(np.load(W + 'm/' + old + '/mask4.npy'), (Wd, H), interpolation=0) > .5
    s = np.zeros((H, Wd), np.uint8); cv2.fillPoly(s, [np.array(SHIELD, np.int32) * 4], 1); s = s > 0
    body = m.copy(); body[:4200] = False; body[:, :700] = False; body[:, 5700:] = False
    F = {k: find(k) for k in (old, new)}
    for k, (P, R, T) in F.items():
        print(k, 'shield: flat green %.2f %%, red %.2f %%, fine texture %.4f | wing cases: flat green %.2f %%, red %.2f %%, fine texture %.4f stops' % (100 * P[s].mean(), 100 * R[s].mean(), T[s].mean(), 100 * P[body].mean(), 100 * R[body].mean(), T[body].mean()))
    for nm, i in (('flat green', 0), ('red', 1)):
        a, b = F[old][i], F[new][i]; k = np.ones((9, 9), np.uint8)
        for t, d in (('only new', (b > 0) & (cv2.dilate(a, k) == 0) & m), ('only old', (a > 0) & (cv2.dilate(b, k) == 0) & m)):
            d = cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_OPEN, disc(4)); n, _, st, c = cv2.connectedComponentsWithStats(d); o = 1 + np.argsort(-st[1:, 4])[:8]
            print(nm, t, '%.3f %% of the animal, %d pieces; largest:' % (100 * d.sum() / m.sum(), n - 1), ' '.join('%d,%d(%d)' % (c[j][0], c[j][1], st[j, 4]) for j in o))
