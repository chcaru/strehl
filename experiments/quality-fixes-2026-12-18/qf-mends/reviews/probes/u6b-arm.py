"""The green arm at 2566,2980. The planes 120 to 140 beside the newer final and the new file, at 6 times. In numbers: along the arm (every 2 px from 2558,2966 to its tip at 2566,2982) the green
over the mean of the px 5 px to each side across it, in each file and in the light of each plane (root of the light, share of its ground). And the likeness of the fine drawing (.7 less 3 px) of a 21 px crop with
each plane, newer and new: a rim of a blurred disc moves from plane to plane, an edge that is in the scene stays."""
from base3 import *
z = np.load(O / 'cubes-two.npz')['2566,2980']; h = 24; X0, Y0 = 2566 - h, 2980 - h; A_ = [(2558, 2966), (2560, 2969), (2562, 2972), (2564, 2975), (2565, 2978), (2566, 2981)]; V = {q: crop(arr(q), 2566, 2980, h) for q in (NEWER, NOGRID, BOTH)}
def ridge(q):
    g = cv2.GaussianBlur(np.float32(q[..., 1]), (0, 0), .6); out = []
    for x, y in A_:
        i, j = y - Y0, x - X0; v = max(((g[i + d, j + e], d, e) for d in (-2, -1, 0, 1, 2) for e in (-2, -1, 0, 1, 2)), key=lambda t: t[0]); a, b = i + v[1], j + v[2]; out.append(round(float(g[a, b] / np.mean([g[min(a - 3 + 0, 48), min(b + 5, 48)], g[a + 3, b - 5]]) - 1) * 100))
    return out
print('ridge over the px beside it, per cent, at', A_); [print(f'  {k:8}', ridge(v)) for k, v in V.items()]; s = [np.float32(z[max(k - 1, 0):k + 2]).mean(0) for k in range(len(z))]; [print('   plane', k, ridge(s[k])) for k in range(120, 142, 2)]
fine = lambda q: (cv2.GaussianBlur(q, (0, 0), .7) - cv2.GaussianBlur(q, (0, 0), 3))[..., 1]; w = np.s_[h - 14:h + 7, h - 12:h + 5]; c = {q: [round(float(np.corrcoef(fine(V[q])[w].ravel(), fine(s[k])[w].ravel())[0, 1]), 2) for k in range(118, 144, 2)] for q in V}; print('likeness, planes 118 to 142:'); [print('  ', k, v) for k, v in c.items()]
u = np.s_[4:45, 4:45]; ref = V[NEWER][u].reshape(-1, 3).mean(0); lev = lambda p: p[u] * (ref / p[u].reshape(-1, 3).mean(0)); t = [tile([V[NEWER][u], V[BOTH][u], V[NOGRID][u]] + [lev(s[k]) for k in (128, 130, 132)], '2566,2980 newer | NEW | no grid | planes 128 130 132', 6), tile([lev(s[k]) for k in (118, 121, 124, 126, 134, 138)], 'planes 118 121 124 126 134 138', 6)]; sheet('u6b', t)
