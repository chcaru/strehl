"""Review of qf-closeupp0: the picture of the knocked input beside the same frames unknocked.
python -I knocklook.py <knocked master> <sound master> <out txt> <out png>"""
import sys
import cv2, numpy as np, tifffile
from PIL import Image, ImageDraw
k, s = (np.ascontiguousarray(tifffile.imread(p)) for p in sys.argv[1:3]); L = []
def say(t): L.append(t); print(t, flush=True)
u = lambda a: np.clip(110 * (v := cv2.GaussianBlur(np.maximum(a[..., 1], 0) ** .4, (0, 0), 1.2)[::2, ::2]) / (cv2.GaussianBlur(v, (0, 0), 30) + .05), 0, 255).astype(np.uint8)
si = cv2.SIFT_create(nfeatures=30000, contrastThreshold=.02); a, da = si.detectAndCompute(u(s), None); b, db = si.detectAndCompute(u(k), None)
m = [p[0] for p in cv2.BFMatcher().knnMatch(da, db, k=2) if p[0].distance < .75 * p[1].distance]
x = np.float64([a[q.queryIdx].pt for q in m]) * 2 + .5; y = np.float64([b[q.trainIdx].pt for q in m]) * 2 + .5
left = np.arange(len(x)); maps = []
for r in range(3):
    H, inl = cv2.estimateAffinePartial2D(x[left], y[left], method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=20000); q = inl.ravel() > 0
    maps.append(H); c = np.median(x[left][q], 0)
    say('group %d: %d of %d matches move together, round (%d, %d): scale %.5f, turn %+.2f mrad, shift there (%+.1f, %+.1f) native px' % (r + 1, q.sum(), len(x), *c, np.hypot(H[0, 0], H[1, 0]), 1e3 * np.arctan2(H[1, 0], H[0, 0]), *(H @ [*c, 1] - c)))
    left = left[~q]
P = [H @ np.c_[x, np.ones(len(x))].T for H in maps[:2]]; e = [np.hypot(*(p.T - y).T) for p in P]
g1, g2 = e[0] < 3, (e[1] < 3) & (e[0] >= 3); d = np.hypot(*(P[0] - P[1])); say('the two groups are apart by %.1f native px rms over the matches' % np.sqrt((d ** 2).mean()))
# tiles holding both groups, and the loss of fine contrast against the sound picture
best = []
for Y in range(200, 5900, 200):
    for X in range(200, 9100, 200):
        w = (abs(x[:, 0] - X) < 150) & (abs(x[:, 1] - Y) < 150); n1, n2 = (w & g1).sum(), (w & g2).sum(); best.append((min(n1, n2), n1, n2, X, Y))
best.sort(reverse=True); say('places holding both groups (matches of each): ' + ', '.join('(%d, %d) %d/%d' % (b[3], b[4], b[1], b[2]) for b in best[:6]))
pk = []
for b in best:
    if all(abs(b[3] - p[0]) + abs(b[4] - p[1]) > 700 for p in pk): pk.append((b[3], b[4]))
    if len(pk) == 4: break
n = 300; im = Image.new('RGB', (4 * (n + 6), 2 * (n + 18))); D = ImageDraw.Draw(im)
def pic(t):
    v = np.clip(t * 6, 0, 1); v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055); return Image.fromarray((v * 255 + .5).astype(np.uint8))
for i, (X, Y) in enumerate(pk):
    q = (maps[0] @ [X, Y, 1]).round().astype(int)
    for j, (t, o, lb) in enumerate(((s, (X, Y), 'sound'), (k, q, 'knocked, engine says 141 placed'))):
        x0, y0 = int(np.clip(o[0] - n // 2, 0, 9504 - n)), int(np.clip(o[1] - n // 2, 0, 6336 - n))
        im.paste(pic(t[y0:y0 + n, x0:x0 + n]), (i * (n + 6), j * (n + 18) + 18)); D.text((i * (n + 6) + 3, j * (n + 18) + 3), '%s %d,%d' % (lb, x0, y0), fill=(255, 255, 255))
im.save(sys.argv[4]); open(sys.argv[3], 'w', newline='\n').write('\n'.join(L) + '\n')
