from shots import *
import json
# twenty places by lot (seed 5) where the call and the chosen outline part and the single shots are kept: merge | with lines | the sharp shot, 3:1
r = np.random.default_rng(5); rr = 45; k = 3; out = []
BM = G + 'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff'
def cut(a, x, y): 
    o = np.zeros((2*rr, 2*rr, *a.shape[2:]), np.float32); y0, x0 = max(y-rr, 0), max(x-rr, 0); c = np.asarray(a[y0:y+rr, x0:x+rr]); o[y0-y+rr:y0-y+rr+c.shape[0], x0-x+rr:x0-x+rr+c.shape[1]] = c; return o
for n, wins, M, fin, count in (('scarab', ('scarab', '300be2a2eb35247acef07706', '0d51e8906c6fe35784abf9c0'), M0, 'green-scarab-a2', 12), ('beetle', ('beetle',), BM, 'black-jewel-beetle-b-deep', 8)):
    m = up(M); ch = cv2.imread(f'C:/strehl-scratch/impl/wt/tb-review-outline/finishes/{fin}/chosen/outline.png', -1); b = np.load(f'body-{n}-master.npy', mmap_mode='r'); L = sorted(json.load(open(f'line1-{n}-master.json')), key=lambda q: -q['px']); W = {}; pool = []
    for w in wins:
        W[w] = Shots(w, M); pool += [(i, w) for i, q in enumerate(L) if W[w].holds(q['x'], q['y'], 100) and not any(i == p[0] for p in pool)]
    print(n, 'places with shots', len(pool)); take = sorted(pool[i] for i in r.permutation(len(pool))[:count]); pool = None
    for i, w in take:
        x, y = L[i]['x'], L[i]['y']; p = W[w].sharp([(x, y)])[0]; v = big(soft(cut(m, x, y), 14848/60), k)[..., ::-1].copy(); u = v.copy()
        for a, col in ((cut(ch, x, y) > 8, (0, 255, 255)), (cut(b, x, y) > 0, (40, 40, 255))): cs, _ = cv2.findContours(big(a.astype(np.uint8), k), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(u, cs, -1, col, 1)
        s = big(soft(W[w].cut(p[0], x, y, rr), 14848/60), k)[..., ::-1].copy() if p and p[0] is not None else v * 0
        cv2.putText(v, f"{n[0]}{i}{L[i]['kind'][0]} {x},{y}", (4, 14), 0, .45, (255, 255, 255), 1); cv2.putText(s, f'plane {W[w].w.numbers[p[0]] if p and p[0] is not None else None}', (4, 14), 0, .45, (255, 255, 255), 1); out.append(np.pad(np.hstack([v, u, s]), ((1, 1), (1, 4), (0, 0)), constant_values=110)); print(n, i, w[:6], p)
    del W
for h in (0, 1): t = out[h*10:h*10+10]; cv2.imwrite(f'nearer-{h}.png', np.vstack([np.hstack(t[j:j+2]) for j in range(0, len(t), 2)]))
