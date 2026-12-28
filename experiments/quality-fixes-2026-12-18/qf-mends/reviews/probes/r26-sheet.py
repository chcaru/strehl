"""The lights of r25, sheet of all: newer, candidate, shot through the finish, the three planes at the best depth (tint of the newer), 25 px at 6 times, a small mark above the place."""
from base import *
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); KERNEL = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); t = []; L = []
for n in WINDOWS:
    o = json.loads((O / f'colours-{n}.json').read_text()); z = np.load(O / f'colours-{n}.npz')
    for q, r in enumerate(o):
        b = z['box'][q]; p = z[str(q)]; same = [l for l in L if abs(l['x'] - r['x']) < 4 and abs(l['y'] - r['y']) < 4]
        if same: same[0]['also'] = same[0].get('also', '') + r['colour']; continue
        L.append(r); x, y = r['x'], r['y']; c = np.zeros((25, 25, 3), np.float32); P_ = np.pad(p, ((12, 12), (12, 12), (0, 0)))[y - Y - b[0]:y - Y - b[0] + 25, x - b[2]:x - b[2] + 25]; a = np.float32(N[y - Y - 12:y - Y + 13, x - 12:x + 13]) / 257; m = (P_.max(2) > 0) & (P_.max(2) < np.quantile(P_.max(2), .7)); P_ = P_ * (a[m].mean(0) / np.maximum(P_[m].mean(0), 1e-6)); r['i'] = len(L) - 1
        g = np.hstack([np.pad(np.uint8(np.clip(v, 0, 255)).repeat(6, 0).repeat(6, 1), ((16, 2), (1, 1), (0, 0))) for v in (a, *(np.float32(v[y - Y - 12:y - Y + 13, x - 12:x + 13]) / 257 for v in (C, S)), P_)]); cv2.putText(g, f"{r['i']}: {x},{y} {r['colour']} {r['newer']}>{r['candidate']} shot {r['shot']} | plane {r['depth']} z {r['z']} ({r['its shot']})", (3, 12), 0, .42, (255,) * 3, 1); t.append(g)
for r in L:
    x, y = r['x'], r['y']; g = np.s_[y - Y - 8:y - Y + 9, x - 8:x + 9]; K = KERNEL; r['all'] = [[round(float(v)) for v in cv2.filter2D(np.float32(q[g]) / 257, cv2.CV_32F, K)[7:10, 7:10].max((0, 1))] for q in (N, C, S)]; print(r['i'], (x, y), r['colour'] + r.get('also', ''), 'rgb newer', r['all'][0], 'candidate', r['all'][1], 'shot', r['all'][2], 'plane', r['depth'], 'shot', r['its shot'])
json.dump(L, open(O / 'colours.json', 'w')); print(len(L), 'places'); t += [t[0] * 0] * (-len(t) % 3)
for k in range(0, len(t), 30): cv2.imwrite(str(O / f'r26-{k // 30}.png'), np.vstack([np.hstack(t[i:i + 3]) for i in range(k, min(k + 30, len(t)), 3)])[..., ::-1])
