"""Hairs: a line filter (13 px long, one px and a half wide less its flanks, 16 ways) over the changed px. A piece of 7 px or more that stood 6 steps or more in the newer final and holds
under .7 in the candidate, and the other way round. Each beside the mend's shot through the finish and its line there. Control: the two hair roots must be named as gained."""
from base import *
from bench import stripes; T = sys.modules['bench.stripes']; back = lambda q: np.clip(T.without((np.float32(q) / 65535) ** 1.1), 0, 1) ** (1 / 1.1) * 255; N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); D = np.load(O / 'moved.npy', mmap_mode='r'); who, mends = parts()
K, LONG = [], int(sys.argv[1]) if len(sys.argv) > 1 else 7
for k in range(16):
    a = np.pi * k / 16; j, i = np.meshgrid(np.arange(-9, 10), np.arange(-9, 10)); u, v = j * np.cos(a) + i * np.sin(a), -j * np.sin(a) + i * np.cos(a); g = np.exp(-(u / 4.5) ** 4) * (np.exp(-v ** 2 / 1.1) / np.exp(-np.arange(-9, 10) ** 2 / 1.1).sum() - .5 * (np.exp(-(v - 3.4) ** 2 / 1.6) + np.exp(-(v + 3.4) ** 2 / 1.6)) / np.exp(-np.arange(-9, 10) ** 2 / 1.6).sum()); g -= g.mean(); K.append(np.float32(g / np.abs(np.exp(-(u / 4.5) ** 4)[9]).sum() if False else g / g[g > 0].sum() * 1.))
ONE = int(sys.argv[2]) if len(sys.argv) > 2 else None                       # 0, 1, 2: in that colour alone, for the brightest colour of a px can hide the others
line = lambda a: np.max([cv2.filter2D(a.max(2) if ONE is None else a[..., ONE].copy(), cv2.CV_32F, k) for k in K], 0)
mv = (np.asarray(D) > 1).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(mv, np.ones((9, 9), np.uint8))); got = {'lost': [], 'gained': []}
for q in range(1, n):
    x, y, w, h = (int(v) for v in st[q, :4]); s = np.s_[max(y - 20, 0):y + h + 20, max(x - 20, 0):x + w + 20]; a, b, c = (line(back(v[s])) for v in (N, C, S)); on = (lab[s] == q) & (cv2.dilate(mv[s], np.ones((3, 3), np.uint8)) > 0)
    for name, p, r in (('lost', a, b), ('gained', b, a)):
        m = ((p > 6) & (p == cv2.dilate(p, np.ones((1, 3)))) | (p > 6) & (p == cv2.dilate(p, np.ones((3, 1))))) & (cv2.dilate(r, np.ones((3, 3))) < .7 * p) & on; k, l, t, mid = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        for z in range(1, k):
            if max(t[z, 2], t[z, 3]) < LONG: continue
            i, j = np.nonzero(l == z); o = np.argsort(j if t[z, 2] >= t[z, 3] else i)[len(i) // 2]; e = (i, j); near = lambda v: float(np.median(cv2.dilate(v, np.ones((3, 3)))[e])); got[name].append((int(j[o]) + s[1].start, int(i[o]) + s[0].start + Y, int(max(t[z, 2], t[z, 3])), round(near(a), 1), round(near(b), 1), round(near(c), 1), int(who[i[o] + s[0].start, j[o] + s[1].start])))
print({k: len(v) for k, v in got.items()}); json.dump(got, open(O / ('hairs.json' if ONE is None else f'hairs-{ONE}.json'), 'w')); print('hair roots gained?', [g for g in got['gained'] if min(np.hypot(g[0] - 1767, g[1] - 3143), np.hypot(g[0] - 1734, g[1] - 3495)) < 12]); L = got['lost']; print('lost, and the shot has .8 of it or more:', [g for g in L if g[5] >= .8 * g[3]]); print('lost, all:', sorted(L, key=lambda g: g[4] - g[3])[:12]); tiles = []
if ONE is not None: old = json.loads((O / 'hairs.json').read_text())['lost']; L = [g for g in L if all(np.hypot(g[0] - h[0], g[1] - h[1]) > 9 for h in old)]; print('not on the list of the brightest colour:', len(L))
for g in sorted(L, key=lambda g: -g[5] / g[3]):
    x, y = g[:2]; t = np.hstack([np.pad((np.asarray(v[y - Y - 15:y - Y + 16, x - 15:x + 16]) // 257).astype(np.uint8).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for v in (N, C, S)]); cv2.putText(t, f'{x},{y} {g[2]}px {g[3]}>{g[4]} shot {g[5]}', (3, 12), 0, .42, (255,) * 3, 1); tiles.append(t)
tiles += [np.zeros((173, 471, 3), np.uint8)] * (-len(tiles) % 3)
for k in range(0, len(tiles), 30): cv2.imwrite(str(O / f'r13-{"" if ONE is None else "rgb"[ONE] + "-"}{k // 30}.png'), np.vstack([np.hstack(tiles[i:i + 3]) for i in range(k, min(k + 30, len(tiles)), 3)])[..., ::-1])
