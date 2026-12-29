"""Which kept shot shows the place of a disc as both files show its surroundings? For every plane: the root of its light, its square and its fine step are led to the finished file by one map per colour, fitted only where the final and the file from before agree
(from the disc's edge outward, most weight within 10 px), and the error left there is the plane's mark. The planes are ranked by that mark alone, so neither side is favoured. Then the disc is asked with the best five.
Control: the same at 12 discs of the same size laid on untouched px of the ring, where a file with that disc's px blurred by 1 px takes the part of 'before': the untouched file must win."""
from importlib import import_module; import sys; sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0]); z4 = import_module('z4-judge'); from importlib import reload
import numpy as np, json, cv2; O, D, rr, H = z4.O, z4.D, z4.rr, z4.H; rms = z4.rms; gi, gj = np.mgrid[-H:H + 1, -H:H + 1]
def design(v): s = np.sqrt(np.maximum(v, 0)) / 12; f = s - cv2.GaussianBlur(s, (0, 0), 1.0); return np.concatenate([s, s ** 2 / 5, f, np.ones((*s.shape[:2], 1), np.float32)], 2).astype(np.float64)
def lead(X, K, u):
    A = X.reshape(-1, X.shape[2]); y = K.reshape(-1, 3).astype(np.float64); w = u.ravel().astype(np.float64); R = np.eye(A.shape[1]) * w.sum() * .02; R[-1, -1] = 1e-6; B = np.linalg.solve((A * w[:, None]).T @ A + R, (A * w[:, None]).T @ y); e = np.abs(y - A @ B).max(1); w2 = w * np.minimum(1, 10 / np.maximum(e, 1e-3)); R = np.eye(A.shape[1]) * w2.sum() * .02; R[-1, -1] = 1e-6; B = np.linalg.solve((A * w2[:, None]).T @ A + R, (A * w2[:, None]).T @ y); return (A @ B).reshape(K.shape).astype(np.float32)
def ask(pl, K, B, c, r, ok, top=5):
    d = np.hypot(gi - c[0], gj - c[1]); u = ok * np.exp(-np.maximum(d - r, 0) / 6); near = ok & (d < r + 8); e = []
    for v in pl: Z = lead(design(v), K, u); e.append((rms(K - Z, near), Z))
    o = np.argsort([x[0] for x in e])[:top]; return o, [e[k][0] for k in o], [e[k][1] for k in o]
say = lambda k, b: 'alike' if .9 * b <= k <= b / .9 else 'nearer' if k < b else 'FARTHER'
if __name__ == '__main__':
    out = []; good = bad = same = 0
    for r in json.load(open(O / 'rows.json')):
        q = r['q']; d = D[q]; pl = np.load(O / f'pl-{q}.npy'); num = json.load(open(O / f"num-{d['win'][-1]}.json")); K = z4.cut('final', d); B = np.load(O / f'bef-{q}.npy'); part = np.abs(K - B).max(-1); ok = (part < .5) & (rr > r['r'] + 1); m = (rr <= r['r'] + 1) & (part > 0); o, ring, Z = ask(pl, K, B, (0, 0), r['r'], ok); kb = [(rms(K - z, m), rms(B - z, m)) for z in Z]; vs = [say(*x) for x in kb]
        r['ring'] = [dict(plane=num[int(k)], ring=round(g, 1), kept=round(a, 1), before=round(b, 1), says=v) for k, g, (a, b), v in zip(o, ring, kb, vs)]; np.save(O / f'led-{q}.npy', np.array(Z[:3])); out.append(r)
        rng = np.random.default_rng(q); a = rng.uniform(0, 6.28); c = (int(round(np.sin(a) * (r['r'] + 14))), int(round(np.cos(a) * (r['r'] + 14)))); dd = np.hypot(gi - c[0], gj - c[1]); mm = dd <= r['r'] + 1
        if (part[mm] < .5).all() and max(map(abs, c)) + r['r'] + 3 < H:
            Bl = K.copy(); Bl[mm] = cv2.GaussianBlur(K, (0, 0), 1)[mm]; o2, g2, Z2 = ask(pl, K, Bl, c, r['r'], (part < .5) & (dd > r['r'] + 1), 1); t = say(rms(K - Z2[0], mm), rms(Bl - Z2[0], mm)); good += t == 'nearer'; bad += t == 'FARTHER'; same += t == 'alike'
        print(r['kind'], r['x'], r['y'], 'apart', r['apart'], '|', *[f"{x['plane']}: ring {x['ring']} kept {x['kept']} before {x['before']} {x['says']};" for x in r['ring']], flush=True)
    print('control, a blurred disc on untouched px: untouched nearer', good, 'alike', same, 'farther', bad); json.dump(out, open(O / 'ring.json', 'w'))
