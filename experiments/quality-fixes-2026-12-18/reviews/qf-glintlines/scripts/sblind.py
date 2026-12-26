"""Point D: line S blind. The twelve largest changes of the guard per window and arm by the author's rule, but 256 px and more inside the cut edges; two real shots, then without and with the guard, shuffled. The key is written apart."""
import random; from w import *; from shots import choose, crops; import cv2
rng = random.Random(90817); K = {}; Z, HF = 3, 28; B = G/'blind'; B.mkdir(exist_ok=True); J = []
def tone(v, g, k): v = np.clip(v*g*k, 0, 1); return (255*np.where(v <= .0031308, 12.92*v, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)).astype(np.uint8)
for n in ('dragonfly', 'scarab', 'beetle'):
    X, Y = corner(WIN[n]); h = head(WIN[n]); W, H = 2*h['rect'][3], 2*h['rect'][2]; A = {a: np.load(G/f'cols/{n}/{a}.npy', mmap_mode='r') for a in ('today', 'today+guard', 'ring-8', 'ring-8+guard')}; P = []
    for a in ('today', 'ring-8'):
        L = json.loads((R/f'qf-glintlines/work/places-{n}-{a}.json').read_text()); P += [(a, q['x'], q['y']) for q in L if 256 <= q['x']-X < W-256 and 256 <= q['y']-Y < H-256][:12]
    ks, _ = choose(n, [(x, y) for _, x, y in P], np.asarray(A['today'])); want = {}
    for (a, x, y), kk in zip(P, ks): [want.setdefault(k, []).append((x, y)) for k in set(kk)]
    C = crops(n, want); print(n, len(P), 'places,', len(want), 'shots', flush=True)
    for (a, x, y), (k1, k2) in zip(P, ks): J.append((n, a, x, y, k1, k2, C[k1, x, y], C[k2, x, y], *(np.array(A[b][y-Y-40:y-Y+40, x-X-40:x-X+40]) for b in (a, a+'+guard'))))
rng.shuffle(J); rows = []; c = np.s_[40-HF:40+HF, 40-HF:40+HF]
for i, (n, a, x, y, k1, k2, s1, s2, p, q) in enumerate(J, 1):
    flip = rng.random() < .5; ab = (q, p) if flip else (p, q); K[i] = dict(window=n, arm=a, x=x, y=y, shots=(k1, k2), A='with' if flip else 'without', B='without' if flip else 'with'); g = .45/np.percentile(p[c], 80); line = []
    for t, k in (('normal', 1), ('dark', 1/6), ('bright', 4)):
        for l, v in (('shot 1', s1), ('shot 2', s2), ('A', ab[0]), ('B', ab[1])):
            u = np.pad(tone(v[c], g, k).repeat(Z, 0).repeat(Z, 1), ((18, 3), (0, 3), (0, 0))).copy(); cv2.putText(u, f'{i} {l} {t}', (2, 13), 0, .42, (255,)*3, 1, cv2.LINE_AA); line.append(u)
        line.append(np.zeros((u.shape[0], 8, 3), np.uint8))
    rows.append(np.hstack(line))
    if i % 4 == 0: cv2.imwrite(str(B/f'sheet-{i//4:02}.png'), np.vstack(rows)[..., ::-1]); rows = []
(G/'cols/s-key.json').write_text(json.dumps(K, indent=1)); print('sheets', i//4, u.shape)
