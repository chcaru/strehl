"""The doubtful ones at 9 times: newer, candidate, the mend's shot through the finish, and the middle of three planes about the best one near it (own tint). Heights at the brightest px within 2 px, over the ring."""
from base import *
P = [(4259, 5323), (4332, 5177), (3325, 1846), (3412, 2666), (2083, 3627), (3670, 2620), (4035, 2605), (1957, 3740), (2374, 2767), (3576, 2218), (3207, 2137), (3821, 2574), (3937, 2672), (3537, 2003), (2490, 2278), (3814, 2666), (3484, 2776), (3522, 2750), (2201, 3296), (4125, 5310), (2247, 3107), (3400, 2150), (3131, 2466), (2310, 2797)]
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx); M = {(r['x'], r['y']): r for r in json.loads((O / 'match.json').read_text())}; t = []
def h(p): m = cv2.GaussianBlur(p.max(2), (0, 0), .5); return round(float(m[rr < 1.6].max() - np.median(m[(rr > 2.8) & (rr < 5.6)])))
for n in WINDOWS:
    z = np.load(O / f'planes-{n}.npz'); at = [tuple(q[:2]) for q in z['at'].tolist()]; V = z['light']
    for q in [q for q in P if M[q]['window'] == n]:
        r = M[q]; x, y = q; v = np.sqrt(np.maximum(V[at.index(q)], 0)); a, c, s = (np.float32(b[y - Y - 15:y - Y + 16, x - 15:x + 16]) / 257 for b in (N, C, S)); k0 = r['its shot']; tint = lambda p: p * (c.mean((0, 1)) / np.maximum(p.mean((0, 1)), 1e-6))
        ks = range(max(k0 - 6, 1), min(k0 + 7, len(v) - 1)); mid = {k: tint(np.median(v[k - 1:k + 2], 0)) for k in ks}; kb = max(ks, key=lambda k: h(mid[k]) if min(ks) <= k else -9); print(q, 'newer', h(a), 'candidate', h(c), 'shot finished', h(s), "| planes, raw: at the mend's", h(mid[min(max(k0, min(ks)), max(ks))]), [(k, h(mid[k])) for k in ks][::2])
        g = [np.pad(np.uint8(np.clip(b[4:27, 4:27], 0, 255)).repeat(8, 0).repeat(8, 1), ((16, 2), (1, 1), (0, 0))) for b in (a, c, s, mid[min(max(k0, min(ks)), max(ks))])]; g = np.hstack(g); cv2.putText(g, f'{x},{y} {h(a)}>{h(c)} shot {h(s)} | planes {k0-1}-{k0+1}: {h(mid[min(max(k0, min(ks)), max(ks))])}', (3, 12), 0, .42, (255,) * 3, 1); t.append(g)
cv2.imwrite(str(O / 'r11.png'), np.vstack([np.hstack(t[i:i + 2]) for i in range(0, len(t), 2)])[..., ::-1])
