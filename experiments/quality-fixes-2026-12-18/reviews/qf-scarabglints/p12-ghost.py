"""The mask's edge in finished light: is there a dark valley or a bright line at the edge that neither the cure nor the new master has? The new master is finished here by the finish's own arithmetic, with the trial's outline and level."""
from fin8 import *
import tifffile
NEW = next((HIS.parent / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'; V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('same', 'new')}; mm = np.load(R / 'out/mask-file.npy', mmap_mode='r'); H, W = mm.shape
al = {k: np.load(R / f'out/alpha-{k}.npy', mmap_mode='r') for k in ('same', 'new')}; d = np.asarray(al['same']) != np.asarray(al['new']); m0 = np.rot90(np.load(HIS.parent / 'mixed-TRIAL-3/mask.npy', mmap_mode='r'), 1); print('outline of the cure and of the trial: px that differ', int(d.sum()), 'outside the mask', int((d & (m0 == 0)).sum()), '; boxes at the four places:', {p: int(d[p[1] - 40:p[1] + 40, p[0] - 40:p[0] + 40].sum()) for p in ((4966, 6127), (2785, 8843), (4269, 6982), (1888, 5000))})
wa, wb = (np.load(R / f'out/wide-90-{k}.npy') for k in ('same', 'new')); print('wide level: most apart, stops', float(np.abs(wa - wb).max()) if wa.shape == wb.shape else (wa.shape, wb.shape))
G, valley, ridge, T = {}, np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), 512; se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)); N8 = np.zeros((H, W, 3), np.uint8)
lum = lambda v: cv2.GaussianBlur(v.astype(np.float32) @ np.array([.3, .59, .11], np.float32) / 257, (0, 0), 1.)
for y in range(0, H, T):
    for x in range(0, W, T):
        if not (np.asarray(mm[y:y + T, x:x + T]) > 0).any(): continue
        a, b, c, e = max(y - 32, 0), min(y + T + 32, H), max(x - 32, 44), min(x + T + 32, W - 318); h, w = b - a, e - c; X, Y = c - 44, a + 181; L0, T0 = max(X - 64, 0), max(Y - 64, 0); n = owner(cut(NEW, T0, L0, min(Y + h + 64, 9504) - T0, min(X + w + 64, 6336) - L0), L0, T0, X, Y, w, h, 'new'); m = np.asarray(mm[a:b, c:e]) > 0
        g = {'same': lum(np.asarray(V['same'][a:b, c:e])), 'new': lum(np.asarray(V['new'][a:b, c:e])), 'N': lum(n)}; N8[a:b, c:e] = n >> 8
        near = cv2.dilate(m.astype(np.uint8), np.ones((17, 17), np.uint8)).astype(bool) & (cv2.erode(m.astype(np.uint8), np.ones((17, 17), np.uint8)) == 0); bh = {k: cv2.morphologyEx(v, cv2.MORPH_CLOSE, se) - v for k, v in g.items()}; th = {k: v - cv2.morphologyEx(v, cv2.MORPH_OPEN, se) for k, v in g.items()}
        s = np.s_[y - a:y - a + min(T, H - y), max(x - c, 0):max(x - c, 0) + min(T, e - max(x, c))]; o = np.s_[y:y + s[0].stop - s[0].start, max(x, c):max(x, c) + s[1].stop - s[1].start]
        valley[o] = (near * (bh['new'] - np.maximum(bh['same'], bh['N'])))[s]; ridge[o] = (near * (th['new'] - np.maximum(th['same'], th['N'])))[s]
np.save(R / 'out/N8.npy', N8); dil = np.asarray(mm) > 0; edge = int((dil & (cv2.erode(dil.astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)).sum()); print('edge of the mask', edge, 'px')
for nm, q in (('valley', valley), ('bright line', ridge)):
    for t in (8, 15, 25): print(nm, 'over', t, 'codes:', int((q > t).sum()), 'px')
    n, l, st, c = cv2.connectedComponentsWithStats((q > 10).astype(np.uint8), None, None, None, 8, cv2.CV_32S); o = np.argsort(-st[1:, 4])[:22] + 1; print('   largest (px, x, y, box, most):', [(int(st[i, 4]), int(c[i][0]) - 44, int(c[i][1]) + 181, int(st[i, 2]), int(st[i, 3]), int(q[l == i].max())) for i in o]); print('   of 20 px or more:', int((st[1:, 4] >= 20).sum()))
