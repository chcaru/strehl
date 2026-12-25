"""Blind sheet: single crops of 64 px, 4 times, by lot; arms: sharp plane, today, round 4, the form (the lane's kept picture). python blind10.py -> crops/b-NN.png, out/blind10-key.json
Places: the thirteen; ten of my glints by lot (4 scarab, 3 beetle, 3 dragonfly); five real thin lines near glints by lot (3, 2); five plain places by lot (3, 2), 60 px or more from any glint and lit."""
import json, pathlib, numpy as np, cv2, bench; from orient import AT; from scipy import ndimage as nd
H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); L = pathlib.Path('G:/strehl-work/qf-glintshape'); R = 'G:/strehl-work/qf-pitdiscs/ref/'; rng = np.random.default_rng(101010); PL = []
for o in json.load(open(L / 'ref/thirteen.json')): PL.append(('scarab', o['y'] - AT['scarab'][1], o['x'] - AT['scarab'][0], o['plane'], 'thirteen'))
for W, n in (('scarab', 4), ('beetle', 3), ('dragonfly', 3)): P = np.load(H / f'out/{W}-myglints.npz')['P']; PL += [(W, *map(int, P[k]), 'glint') for k in rng.permutation(len(P))[:n]]
for W, n in (('scarab', 3), ('beetle', 2)):
    T = json.load(open(L / f'r4/out/{W}-thin.json')); V = np.load(R + W + '-today.npy', mmap_mode='r').shape; c = 0
    for k in rng.permutation(len(T)):
        a = np.median(np.array(T[k]['px']), 0).astype(int)
        if 100 < a[0] < V[0] - 100 and 100 < a[1] < V[1] - 100 and c < n: PL.append((W, int(a[0]), int(a[1]), T[k]['plane'], 'hair')); c += 1
for W, n in (('scarab', 3), ('beetle', 2)):
    t = np.load(R + W + '-today.npy')[..., 1]; far = nd.distance_transform_edt(t < 6000) > 60; g = cv2.GaussianBlur(t, (0, 0), 6); far &= g > np.median(t[t > 40]) * .5; far[:300] = far[-300:] = False; far[:, :300] = far[:, -300:] = False; ij = np.argwhere(far); w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide
    for k in rng.permutation(len(ij))[:n]:
        i, j = ij[k]; e = []
        for q in range(len(w.frames)): x = np.ascontiguousarray(w.planes[q][i - 32:i + 32, j - 32:j + 32, 1]).astype('f4'); e.append(((cv2.GaussianBlur(x, (0, 0), 1) - cv2.GaussianBlur(x, (0, 0), 3)) ** 2).mean())
        PL.append((W, int(i), int(j), int(np.argmax(e)), 'plain'))
C = {}
for W in ('scarab', 'beetle', 'dragonfly'):
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; A = [np.load(R + W + '-today.npy', mmap_mode='r'), np.load(R + W + '-q3-r4.npy', mmap_mode='r'), np.load(L / W / 'v-form.npy', mmap_mode='r')]
    for p, (V, i, j, q, k) in enumerate(PL):
        if V == W: s = np.s_[i - 32:i + 32, j - 32:j + 32]; C[p] = [np.asarray(v[s]).astype(float) for v in (w.planes[q], *A)]
def tone(c, ref): g = ref[..., 1]; k = .35 / max(np.median(g), 5); wb = np.median(ref.reshape(-1, 3), 0).mean() / np.maximum(np.median(ref.reshape(-1, 3), 0), 1); x = np.maximum(c * (.5 + .5 * wb), 0) * k; return 255 * (np.minimum(x / (1 + x) * 1.35, 1)) ** (1 / 1.8)
S = [(p, a) for p in range(len(PL)) for a in range(4)]; rng.shuffle(S); rows = []
for n, (p, a) in enumerate(S): im = tone(C[p][a], C[p][1]).repeat(4, 0).repeat(4, 1).astype(np.uint8); im = np.pad(im, ((22, 4), (0, 4), (0, 0))); cv2.putText(im, str(n), (4, 17), 0, .55, (255, 255, 255), 1); rows.append(im)
for s in range(0, len(rows), 12): r = rows[s:s + 12]; cv2.imwrite(str(H / f'crops/b-{s // 12:02d}.png'), np.vstack([np.hstack(r[k:k + 4]) for k in (0, 4, 8)])[..., ::-1])
json.dump(dict(places=PL, shown=[[int(a), int(b)] for a, b in S]), open(H / 'out/blind10-key.json', 'w')); print(len(S), 'crops')
