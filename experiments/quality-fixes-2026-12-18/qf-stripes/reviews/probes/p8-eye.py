"""By my own eye, order by lot, key in a file: 15 cells that only the call names, 15 that only the first measure names, in the chosen scarab; and the beetle's places."""
from base import *
rng = np.random.default_rng(31337); c = json.load(open(R / 'out/counts.json')); q = c['chosen']; me = {(k['x'], k['y']) for k in q['cells']}; his = {(k[0], k[1]) for k in q['his']}
near = lambda p, b: any((p[0] + i, p[1] + j) in b for i in range(-16, 17, 8) for j in range(-16, 17, 8)); A = sorted(p for p in me if not near(p, his)); B = sorted(p for p in his if not near(p, me)); print('only the call', len(A), 'only the first measure', len(B))
def tile(a, x, y, t, k=7, r=16):
    v = lum = np.asarray(a[y - r:y + r, x - r:x + r], np.float32) / 65535; v = np.clip(v / max(np.quantile(v, .985), .05), 0, 1) * 255; v = np.pad(np.uint8(v).repeat(k, 0).repeat(k, 1), ((16, 2), (1, 1), (0, 0))); cv2.putText(v, t, (3, 12), 0, .42, (255,) * 3, 1); return v
some = [('call', *A[i]) for i in rng.permutation(len(A))[:15]] + [('first', *B[i]) for i in rng.permutation(len(B))[:15]]; some = [some[i] for i in rng.permutation(30)]; a = pic(CH)
t = [tile(a, x, y, str(i + 1)) for i, (_, x, y) in enumerate(some)]; cv2.imwrite(str(R / 'out/eye-chosen.png'), np.vstack([np.hstack(t[i:i + 6]) for i in range(0, 30, 6)])[..., ::-1]); json.dump(some, open(R / 'out/eye-key.json', 'w'))
b, d = pic(BCH), pic(BNEW); t = []
for p in c['beetle chosen']['places'] + c['beetle newer']['places']: x, y = p['x'], p['y']; t.append(np.hstack([tile(b, x, y, f'{x},{y} chosen {p["strength"]:.1f}', 6, 18), tile(d, x, y, f'newer', 6, 18)]))
t += [np.zeros_like(t[0])] * (-len(t) % 4); cv2.imwrite(str(R / 'out/eye-beetle.png'), np.vstack([np.hstack(t[i:i + 4]) for i in range(0, len(t), 4)])[..., ::-1])
