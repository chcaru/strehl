"""One table for every doubtful light. Is it real: the mean of five planes about the best depth near the mend's shot (within 6), height of the px over its ring, against the same
figure at 400 px round it that are no glint (z, in the ring's spread); a point that stands still has it in the planes one side AND the other of the best (two halves, each over 1.5).
Then the finished heights by two measures (hat; px over ring) in newer, candidate, shot. Control: the same test at 60 px by lot a window for the false rate."""
from base import *
P = {'one': [(4125, 5310), (4332, 5177), (4259, 5323), (4327, 4896), (4255, 5197), (4110, 5296), (4284, 4691), (4089, 4859), (4256, 4914), (4296, 4529)],
 'two': [(2083, 3627), (2247, 3107), (2114, 3456), (1957, 3740), (2374, 2767), (2330, 2636), (2490, 2278), (2153, 3356), (2030, 3399), (1959, 3425), (2201, 3296)],
 'three': [(3185, 1484), (3325, 1846), (3412, 2666), (4035, 2605), (3670, 2620), (3937, 2672), (3814, 2666), (3821, 2574), (3576, 2218), (3207, 2137), (3537, 2003), (3484, 2776), (3522, 2750)]}
from bench import stripes; T = sys.modules['bench.stripes']; E = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); back = lambda q: np.clip(T.without((np.float32(q) / 65535) ** 1.1), 0, 1) ** (1 / 1.1) * 255
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); who, mends = parts(); h = 24; yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32)
top = lambda m: cv2.dilate(cv2.filter2D(m, cv2.CV_32F, K), np.ones((3, 3), np.uint8)); hat = lambda a: cv2.dilate(cv2.morphologyEx(cv2.GaussianBlur(a.max(2), (0, 0), .5), cv2.MORPH_TOPHAT, E), np.ones((3, 3), np.uint8)); out = []
for n in WINDOWS:
    w = win(n); x0, y0 = w.where(0, 0); near = [(i, m) for i, m in enumerate(mends) if m['window'] == n]; rng = np.random.default_rng(3); todo = [(q, 1) for q in P[n]]
    for x, y in P[n]: a, b = rng.integers(-16, 17, 2); todo += [((int(x + a), int(y + b)), 0)] if abs(a) + abs(b) > 9 else []
    cache = {}
    for (x, y), real in todo:
        c = who[y - Y - 12:y - Y + 13, x - 12:x + 13]; c = c[c >= 0]
        if not len(c): continue
        k0 = mends[int(np.bincount(c).argmax())]['shot']; ks = [k for k in range(k0 - 8, k0 + 9) if 0 <= k < len(w.numbers)]; s = np.s_[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1]; v = np.array([np.sqrt(np.maximum(np.asarray(w.planes[k][s], np.float32), 0)).max(2) for k in ks]); f = np.array([cv2.filter2D(p, cv2.CV_32F, K) for p in v]); flat = np.median(v, 0) < np.quantile(np.median(v, 0), .8); d = np.hypot(*np.mgrid[-h:h + 1, -h:h + 1]); t = f[:, h - 1:h + 2, h - 1:h + 2]
        best = max(range(2, len(ks) - 2), key=lambda i: t[i - 2:i + 3].mean(0).max()); m5 = f[best - 2:best + 3].mean(0); q = m5[h - 1:h + 2, h - 1:h + 2]; at = np.unravel_index(q.argmax(), q.shape); sp = lambda m: 1.4826 * np.median(np.abs(m[flat & (d > 6)] - np.median(m[flat & (d > 6)]))); z = lambda m: float(m[h - 1 + at[0], h - 1 + at[1]] / sp(m)); half = (z(f[best - 2:best].mean(0)), z(f[best + 1:best + 3].mean(0)))
        r = {'at': (x, y), 'asked': real, 'depth': ks[best] - k0, 'z': round(z(m5), 1), 'halves': [round(u, 1) for u in half], 'real': bool(z(m5) > 3 and min(half) > 1.5)}; c = 14; g = np.s_[y - Y - c:y - Y + c + 1, x - c:x + c + 1]; r['hat'] = [int(round(float(hat(back(b[g]))[c, c]))) for b in (N, C, S)]; r['over ring'] = [int(round(float(top(cv2.GaussianBlur(back(b[g]).max(2), (0, 0), .4))[c, c]))) for b in (N, C, S)]; out.append(r)
print('by lot named real:', sum(r['real'] for r in out if not r['asked']), 'of', sum(not r['asked'] for r in out))
for r in sorted((r for r in out if r['asked']), key=lambda r: -r['real']): print({k: v for k, v in r.items() if k != 'asked'}, 'DIMMER' if r['real'] and r['hat'][1] < .8 * r['hat'][0] and r['over ring'][1] < .8 * r['over ring'][0] else '')
json.dump(out, open(O / 'real.json', 'w'))
