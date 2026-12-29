"""Does r9's test know a real point when it sees one? 90 lights of window three that both pictures hold alike (within a tenth, 15 steps or more, in changed px), by lot, and 90 px by lot there."""
from base import *
from bench import stripes; T = sys.modules['bench.stripes']; E = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); hat = lambda a: cv2.morphologyEx(cv2.GaussianBlur(a.max(2), (0, 0), .5), cv2.MORPH_TOPHAT, E); back = lambda q: np.clip(T.without((np.float32(q) / 65535) ** 1.1), 0, 1) ** (1 / 1.1) * 255
N, C = pic('newer'), pic('candidate'); who, mends = parts(); w = win('three'); x0, y0 = w.where(0, 0); h, W = w.shape; rng = np.random.default_rng(11); k0 = []; L = []; first = min(i for i, m in enumerate(mends) if m['window'] == 'three')
for i in rng.permutation(np.arange(first, len(mends))):
    j, k = np.nonzero(who == i); s = np.s_[max(j.min() - 12, 0):j.max() + 13, k.min() - 12:k.max() + 13]; a, b = hat(back(N[s])), hat(back(C[s])); t = (a == cv2.dilate(a, np.ones((5, 5)))) & (a > 15) & (who[s] == i) & (np.abs(cv2.dilate(b, np.ones((3, 3))) - a) < .1 * a)
    for q in rng.permutation(np.argwhere(t))[:2]: L.append((int(q[1]) + s[1].start, int(q[0]) + s[0].start + Y, 1)); k0.append(mends[i]['shot'])
    q = rng.permutation(np.argwhere(who[s] == i))[0]; L.append((int(q[1]) + s[1].start, int(q[0]) + s[0].start + Y, 0)); k0.append(mends[i]['shot'])
    if len(L) > 180: break
v = np.zeros((len(L), 21, 31, 31, 3), np.float32)
for k in range(len(w.numbers)):
    want = [q for q in range(len(L)) if abs(k - k0[q]) <= 10]
    if want:
        p = w.planes[k]
        for q in want: x, y, _ = L[q]; v[q, k - k0[q] + 10] = p[y - y0 - 15:y - y0 + 16, x - x0 - 15:x - x0 + 16]
exec((pathlib.Path(__file__).parent / 'r9-points.py').read_text().split('def tops')[1].join(['def tops', '']).split('for n in WINDOWS')[0], globals()) if False else None
yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx)
def tops(p):
    m = cv2.GaussianBlur(p.max(2), (0, 0), .7); d = m - cv2.GaussianBlur(p.max(2), (0, 0), 2.2); t = (d == cv2.dilate(d, np.ones((3, 3)))) & (rr < 1.6); s = 1.4826 * np.median(np.abs(d[(rr > 5) & (rr < 13)] - np.median(d[(rr > 5) & (rr < 13)]))); return float(d[t].max() / (s + 1e-9)) if t.any() else 0.
for need in (2, 1.5, 1):
    c = [0, 0]; n = [0, 0]
    for q, (_, _, real) in enumerate(L):
        t = np.array([tops(np.sqrt(np.maximum(p, 0))) for p in v[q]]); n[real] += 1; c[real] += max((t[i:i + 5] > need).sum() for i in range(17)) >= 4
    print('over', need, 'times the spread, four of five planes: known lights named', c[1], 'of', n[1], '; px by lot', c[0], 'of', n[0])
