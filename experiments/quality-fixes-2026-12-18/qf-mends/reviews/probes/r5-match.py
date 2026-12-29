"""The same question, the plane chosen by the picture: the plane whose fine drawing within 5 px of the light is most like the newer final's, and the one most like the candidate's.
A light that the shots have is there in the first, at its place, and stands still in the planes beside it. Sheets by window for the eye, those out where no plane is like the newer (under .5)."""
from base import *
N, C = pic('newer'), pic('candidate'); yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx); near = rr < 5.2
fine = lambda m: cv2.GaussianBlur(m, (0, 0), .5) - cv2.GaussianBlur(m, (0, 0), 2.2)
def like(a, V):
    f = np.stack([fine(a[..., c]) for c in range(3)], -1)[near]; f = f - f.mean(0); out = []
    for p in V: g = np.stack([fine(p[..., c]) for c in range(3)], -1)[near]; g = g - g.mean(0); w = (f * g).sum(); out.append(float(w / np.sqrt((f * f).sum() * (g * g).sum() + 1e-9)))
    return np.array(out)
def rise(m, r0=1.6): m = cv2.GaussianBlur(m, (0, 0), .5); return float(m[rr < r0].max() - np.median(m[(rr > 2.8) & (rr < 5.6)])), float(np.median(m[(rr > 2.8) & (rr < 5.6)]))
fell = {tuple(g[:2]): g[2:] for g in json.loads((O / 'fell.json').read_text())['fell']}; his = {(o['x'], o['y']): (o['before'], o['after']) for o in json.loads((A / 'out/check-lights.json').read_text())['fell']}; rows = []; seen = set()
for name in WINDOWS:
    z = np.load(O / f'planes-{name}.npz'); V_ = z['light']
    for (x, y, mine), v in zip(z['at'].tolist(), V_):
        if (x, y) in seen: continue
        seen.add((x, y)); a, b = (np.float32(p[y - Y - 15:y - Y + 16, x - 15:x + 16]) / 257 for p in (N, C)); root = np.sqrt(np.maximum(v, 0)); la, lb = like(a, root), like(b, root); ka, kb = int(la.argmax()), int(lb.argmax())
        tint = lambda p, q: np.stack([p[..., c] * q[..., c].mean() / max(p[..., c].mean(), 1e-6) for c in range(3)], -1)
        ha, hb = rise(a.max(2)), rise(b.max(2)); hs = [rise(tint(root[np.clip(ka + j, 0, len(v) - 1)], a).max(2)) for j in (-2, -1, 0, 1, 2)]; hb2 = rise(tint(root[kb], b).max(2)); h = fell.get((x, y)) or his[x, y]
        r = {'x': x, 'y': y, 'window': name, 'height': list(h), 'rise newer': round(ha[0]), 'rise candidate': round(hb[0]), 'shot of the newer': ka, 'like': round(la[ka], 2), 'its rise -2..2': [round(q[0]) for q in hs], 'shot of the candidate': kb, 'like candidate': round(lb[kb], 2), 'its rise': round(hb2[0]), 'candidate like the newer\'s shot': round(float(lb[ka]), 2), 'newer like the candidate\'s shot': round(float(la[kb]), 2)}
        w = lambda q: np.uint8(np.clip(q, 0, 255)).repeat(5, 0).repeat(5, 1); t = [w(a), w(b)] + [w(tint(root[np.clip(ka + j, 0, len(v) - 1)], a)) for j in (-2, 0, 2)] + [w(tint(root[np.clip(kb + j, 0, len(v) - 1)], b)) for j in (-2, 0, 2)]
        t = np.hstack([np.pad(q, ((16, 2), (1, 1), (0, 0))) for q in t]); cv2.putText(t, f"{x},{y} {h[0]:.0f}>{h[1]:.0f} | newer {r['rise newer']} cand {r['rise candidate']} | plane {ka} like {la[ka]:.2f} rise {r['its rise -2..2']} | plane {kb} like {lb[kb]:.2f} rise {r['its rise']}", (3, 12), 0, .42, (255,) * 3, 1); r['tile'] = t; rows.append(r)
keep = [r for r in rows if r['like'] >= .5 and max(r['its rise -2..2'][1:4]) >= .4 * max(r['rise newer'], 6)]; print(len(rows), 'lights; a plane like the newer there (.5) and a light in it:', len(keep)); keep.sort(key=lambda r: -r['like'])
for k in range(0, len(keep), 10): cv2.imwrite(str(O / f'r5-{k // 10:02d}.png'), np.vstack([r['tile'] for r in keep[k:k + 10]])[..., ::-1])
for r in rows: del r['tile']
json.dump(rows, open(O / 'match.json', 'w'), indent=0); print('likeness of the best plane, quarters', np.percentile([r['like'] for r in rows], [10, 25, 50, 75, 90]).round(2))
