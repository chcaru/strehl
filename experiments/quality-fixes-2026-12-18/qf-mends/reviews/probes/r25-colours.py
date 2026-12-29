"""The second search, colour by colour, because r2 looked at the brightest colour only and missed a green speck beside a red band. In every mend, each colour by itself: a top of the
newer final (px over its ring, 6 steps or more) that the candidate holds under four fifths of. Then the planes: the mean of five planes at each depth within 12 of the mend's shot must
have a top of that colour within 1.5 px, z over 2 (over the spread of the same figure round it), and as much in the two planes each side (over 1.3). python r25-colours.py <window> [known: the same test on tops that the candidate holds alike, for what the search misses]"""
from base import *
n, KNOWN = sys.argv[1], len(sys.argv) > 2; N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); who, mends = parts(); w = win(n); x0, y0 = w.where(0, 0); H, W = w.shape; mine = [i for i, m in enumerate(mends) if m['window'] == n]; R0 = 12
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); ff = lambda a: cv2.filter2D(a, cv2.CV_32F, K); mx = lambda a: cv2.dilate(a, np.ones((3, 3), np.uint8)); hit = {}
for i in mine:
    j, k = np.nonzero(who == i); s = (max(j.min() - 12, y0 - Y), min(j.max() + 13, y0 - Y + H), max(k.min() - 12, x0), min(k.max() + 13, x0 + W)); g = np.s_[s[0]:s[1], s[2]:s[3]]; a, b, c = (ff(np.float32(v[g]) / 257) for v in (N, C, S)); on = cv2.dilate((who[g] == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; t = (a == mx(a)) & (a > 6) & ((mx(b) > .95 * a) if KNOWN else (mx(b) < .8 * a)) & on[..., None]; q = np.argwhere(t); hit[i] = (s, [(int(y), int(x), int(ch), float(a[y, x, ch]), float(mx(b)[y, x, ch]), float(mx(c)[y, x, ch])) for y, x, ch in q])
print(n, 'fallen tops, colour by colour:', sum(len(h[1]) for h in hit.values())); vol = {i: np.zeros((2 * R0 + 1, h[0][1] - h[0][0], h[0][3] - h[0][2], 3), np.float32) for i, h in hit.items() if h[1]}
for k in range(len(w.numbers)):
    want = [i for i in vol if abs(k - mends[i]['shot']) <= R0]
    if want:
        p = w.planes[k]
        for i in want: s = hit[i][0]; vol[i][k - mends[i]['shot'] + R0] = np.sqrt(np.maximum(np.asarray(p[s[0] + Y - y0:s[1] + Y - y0, s[2] - x0:s[3] - x0], np.float32), 0))
out = []
for i in vol:
    v = vol.pop(i) if False else vol[i]; f = np.array([ff(p) for p in v]); sp = lambda m: 1.4826 * np.median(np.abs(m - np.median(m, (0, 1))), (0, 1)) + 1e-6; m5 = np.array([f[d - 2:d + 3].mean(0) for d in range(2, len(f) - 2)]); z5 = np.array([m / sp(m) for m in m5]); s = hit[i][0]
    for y, x, ch, a, b, c in hit[i][1]:
        best = None
        for d in range(len(m5)):
            u = z5[d, max(y - 1, 0):y + 2, max(x - 1, 0):x + 2, ch]; o = np.unravel_index(u.argmax(), u.shape); Yp, Xp = max(y - 1, 0) + o[0], max(x - 1, 0) + o[1]
            if u.max() < 2 or m5[d, Yp, Xp, ch] < m5[d, max(Yp - 1, 0):Yp + 2, max(Xp - 1, 0):Xp + 2, ch].max(): continue
            lo, hi = f[d:d + 2].mean(0), f[d + 3:d + 5].mean(0)
            if min((lo / sp(lo))[Yp, Xp, ch], (hi / sp(hi))[Yp, Xp, ch]) < 1.3: continue
            if best is None or u.max() > best[0]: best = (float(u.max()), mends[i]['shot'] + d + 2 - R0, float(m5[d, Yp, Xp, ch]))
        if best: at0 = float(f[R0 - 1:R0 + 2].mean(0)[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2, ch].max()); out.append({'x': x + s[2], 'y': y + s[0] + Y, 'colour': 'rgb'[ch], 'newer': round(a), 'candidate': round(b), 'shot': round(c), 'z': round(best[0], 1), 'depth': best[1], 'its shot': mends[i]['shot'], 'raw best': round(best[2], 1), 'raw at shot': round(at0, 1), 'mend': i})
if KNOWN: print('KNOWN lights that both pictures hold alike:', sum(len(h[1]) for h in hit.values()), 'named', len(out)); [print(f'  {lo} to {hi} steps:', sum(lo <= o['newer'] < hi for o in out), 'of', sum(lo <= round(q[3]) < hi for h in hit.values() for q in h[1])) for lo, hi in ((6, 10), (10, 20), (20, 40), (40, 999))]; sys.exit()
json.dump(out, open(O / f'colours-{n}.json', 'w'), default=int); print('with a standing point in the planes:', len(out), 'in', len({o['mend'] for o in out}), 'mends')
np.savez(O / f'colours-{n}.npz', **{f'{q}': vol[o['mend']][o['depth'] - mends[o['mend']]['shot'] + R0 - 1:o['depth'] - mends[o['mend']]['shot'] + R0 + 2].mean(0) for q, o in enumerate(out)}, box=np.array([hit[o['mend']][0] for o in out]))
