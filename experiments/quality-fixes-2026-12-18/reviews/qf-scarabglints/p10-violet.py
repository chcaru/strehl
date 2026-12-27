"""Violet and red px beside glints in the finished pictures, by the author's measure and without its word on blue; what small discs of the cure would take away of them, and of the gain."""
from rv import *
V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('chosen', 'old', 'same', 'new')}; m = np.load(R / 'out/mask-file.npy'); H, W = m.shape; on = m > 25; D8 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)); near = cv2.dilate(on.astype(np.uint8), D8) > 0
def find(p, where, blue):
    q = np.zeros((H, W), np.uint8); s = np.zeros((H, W), np.uint8)
    for y in range(0, H, 500):
        a, b = max(0, y - 8), min(H, y + 508); i = (np.asarray(p[a:b]) / 257).round().astype(np.int16); o = np.maximum(np.maximum(i[..., 0], i[..., 2]) - i[..., 1], 0).astype(np.uint8); mo = cv2.medianBlur(o, 7); c = np.s_[y - a:y - a + min(500, H - y)]
        t = (o > 40) & (o.astype(int) > mo.astype(int) + 40); t = t & (i[..., 2] > i[..., 1] + 25) if blue else t; q[y:y + 500] = t[c] & where[y:y + 500]; s[y:y + 500] = o[c]
    return q, s
def groups(q, s):
    n, l, st, c = cv2.connectedComponentsWithStats(q, None, None, None, 8, cv2.CV_32S); return sorted([(int(st[i, 4]), int(c[i][0]) - 44, int(c[i][1]) + 181, int(s[l == i].max())) for i in range(1, n)], reverse=True)
for blue in (True, False):
    for k, p in V.items(): q, s = find(p, on, blue); g = groups(q, s); print('violet' if blue else 'violet or red', k, int(q.sum()), 'px,', len(g), 'groups,', sum(v[0] > 1 for v in g), 'of 2 px or more', g[:14])
qn, s = find(V['new'], on, True); qs, _ = find(V['same'], on, True); g = groups(qn, s); json.dump(g, open(R / 'out/violet.json', 'w'))
f = np.zeros((H, W), np.float32); yy, xx = np.mgrid[-12:13, -12:13]
for px, x, y, _ in g:
    if qs[max(y - 181 - 3, 0):y - 181 + 4, x + 44 - 3:x + 44 + 4].any(): continue
    r = 2 + np.sqrt(px / np.pi) ; d = np.clip((r + 2 - np.hypot(yy, xx)) / 3, 0, 1); s0 = np.s_[y - 181 - 12:y - 181 + 13, x + 44 - 12:x + 44 + 13]; f[s0] = np.maximum(f[s0], d)
N = np.array(V['new']); w = f > 0; N[w] = (N[w] * (1 - f[w][:, None]) + V['same'][w] * f[w][:, None]).round().astype(np.uint16); q, s = find(N, on, True); d0 = np.abs(V['new'].astype(np.int32) - V['same']).max(2)[on].astype(float).sum(); d1 = np.abs(N.astype(np.int32) - V['same']).max(2)[on].astype(float).sum()
print(f'with discs of 2 to 4 px at each: {int(q.sum())} px violet; discs hold {int(w.sum())} px, {(w & on).sum() / on.sum():.2%} of the mask; of the change under the mask {d1 / d0:.2%} stays'); print('left', groups(q, s)[:10])
def small(p, n): return cv2.resize(np.asarray(p), (W // n, H // n), interpolation=cv2.INTER_AREA)
