"""A comb: light that steps up and down from row to row (or column to column) and holds along it. Read as the second difference across, blurred along (Gauss 4 px), over the light; a glint's surround left out."""
import numpy as np, cv2, replay as r, blocks as b
g = lambda n: np.load(r.G / f'out/{n}.npy')[..., 1].astype(np.float32); z = np.load(r.G / 'out/blocks.npz'); m = np.load(r.G / 'out/v-c2-mask.npy') > .5; ok = np.kron(b.usable(z), np.ones((24, 24), bool)); w = r.window()
def comb(v):
    k = np.array([-.25, .5, -.25], np.float32); sg = np.float32((-1) ** (np.add.outer(np.arange(v.shape[0]), np.zeros(v.shape[1], int)))); a = cv2.sepFilter2D(v, -1, np.ones(1, np.float32), k) * sg; h = cv2.GaussianBlur(a, (0, 0), 3); sg = np.float32((-1) ** (np.add.outer(np.zeros(v.shape[0], int), np.arange(v.shape[1])))); a = cv2.sepFilter2D(v, -1, k, np.ones(1, np.float32)) * sg; u = cv2.GaussianBlur(a, (0, 0), 3); return np.maximum(np.abs(h), np.abs(u))
H, W = ok.shape; pics = {'today': g('my-rule'), 'cure 2': g('v-c2'), 'cure 3': g('v-c3'), 'sharp plane, by two picks': z['refl']}; L = cv2.GaussianBlur(pics['today'], (0, 0), 3)[:H, :W]; hot = cv2.dilate(pics['today'], np.ones((25, 25)))[:H, :W] > 6 * np.maximum(L, 5); k = ok & m[:H, :W] & ~hot & (L > 20)
print(r.W, 'places:', k.sum()); C = {}
for n, v in pics.items(): c = comb(v)[:H, :W] / L; C[n] = c; print('  %-28s comb over the light: median %.4f, 90 %% %.4f, 99 %% %.4f, over 3 %% of the light in %.2f %% of the places' % (n, *np.quantile(c[k], (.5, .9, .99)), 100 * (c[k] > .03).mean()))
d = np.where(k, C['cure 2'] - C['today'], -1); x0, y0 = w.where(0, 0); P = []
for _ in range(4): i, j = np.unravel_index(d.argmax(), d.shape); P.append((x0 + int(j), y0 + int(i), [int(z['s1'][i // 24, j // 24])])); print('  worst', P[-1], 'today %.3f cure %.3f' % (C['today'][i, j], C['cure 2'][i, j])); d[max(i - 60, 0):i + 60, max(j - 60, 0):j + 60] = -1
import crops; crops.sheet(P, r.G / 'comb.png', arms=('my-rule', 'v-c2', 'v-c3'), h=32, big=6)
