"""The master as sent against the master with STREHL_HIGHLIGHT_KNEE=off (made by another lane's build): where do they differ,
and how many of the burnt spots change? python -I kneemasters.py <sent> <knee off> <out npz>
A burnt spot is a connected piece (4 neighbours, as the count of 757 was made) of the sent master with a channel over 1.0. Neutral: smallest channel over
0.8 of the largest at the spot's brightest pixel."""
import sys
import numpy as np, tifffile, cv2
a, b = (tifffile.imread(p) for p in sys.argv[1:3])
t = tifffile.TiffFile(sys.argv[1]).pages[0].tags; u = tifffile.TiffFile(sys.argv[2]).pages[0].tags
for x in t:
    if x.code in u and x.code not in (273, 279) and str(x.value) != str(u[x.code].value): print('tag differs', x.code, str(x.value)[:80], '|', str(u[x.code].value)[:80])
d = np.abs(a - b).max(-1); print('pixels exactly equal %.4f %%; differing %d' % (100 * (d == 0).mean(), (d != 0).sum()))
for k in (1e-6, 1e-4, 1e-3, 1e-2, .05, .1): print('differ by more than %g: %d' % (k, (d > k).sum()))
top = a.max(-1)
for lo, hi in ((-9, .01), (.01, .1), (.1, .3), (.3, .6), (.6, 1), (1, 99)):
    q = (top > lo) & (top <= hi); print('sent master brightest channel %g to %g: %d px, largest difference %.4g, share over 0.001: %.5f' % (lo, hi, q.sum(), d[q].max() if q.any() else 0, (d[q] > 1e-3).mean() if q.any() else 0))
lum = np.array([.2126, .7152, .0722]); la, lb = a @ lum, b @ lum; q = d > 1e-3
print('where they differ: luminance ratio off/sent, 1 %%, median, 99 %%: %s' % np.round(np.percentile(lb[q] / la[q], (1, 50, 99)), 4))
n, lab, st, c = cv2.connectedComponentsWithStats((top > 1).astype(np.uint8), connectivity=4)
rows = []
for i in range(1, n):
    x, y, w, h, area = st[i]; m = lab[y:y + h, x:x + w] == i
    A, B = a[y:y + h, x:x + w][m], b[y:y + h, x:x + w][m]; j = A.max(-1).argmax()
    rows.append((*c[i], area, np.abs(A - B).max(), A[j].min() / A[j].max(), max(B[j].min(), 0) / B[j].max(), *A[j], *B[j], *A.sum(0), *B.sum(0)))
r = np.array(rows); print('burnt spots %d, px %d' % (len(r), r[:, 2].sum()))
for k in (.001, .01, .05, .1): print('spots changing by more than %g in some pixel: %d' % (k, (r[:, 3] > k).sum()))
print('neutral at the brightest pixel (min/max over 0.8): sent %d, off %d; over 0.5: sent %d, off %d' % ((r[:, 4] > .8).sum(), (r[:, 5] > .8).sum(), (r[:, 4] > .5).sum(), (r[:, 5] > .5).sum()))
z = np.zeros(d.shape, bool)
nb = cv2.dilate((top > 1).astype(np.uint8), np.ones((41, 41))) > 0
print('of the pixels differing by over 0.001: %d inside burnt spots, %d within 20 px of one, %d farther' % ((q & (top > 1)).sum(), (q & nb & (top <= 1)).sum(), (q & ~nb).sum()))
np.savez(sys.argv[3], spots=r)
import colorsys
def kind(v):
    h, l, s = colorsys.rgb_to_hls(*np.clip(v / max(v.max(), 1e-9), 0, 1) ** (1 / 2.2)); h *= 360
    return 'red to orange' if h < 40 or h >= 330 else 'yellow' if h < 75 else 'green' if h < 165 else 'cyan' if h < 200 else 'blue' if h < 285 else 'violet'
g = {}
for q in r:
    k = 'neutral when sent' if q[4] > .8 else 'coloured when sent'
    key = (k, kind(q[9:12]) if q[5] < .8 else 'still neutral', 'changes' if q[3] > .01 else 'unchanged'); g[key] = g.get(key, 0) + 1
for k in sorted(g): print('spot is %s; brightest pixel with the roll-off off is %s; %s: %d' % (*k, g[k]))
