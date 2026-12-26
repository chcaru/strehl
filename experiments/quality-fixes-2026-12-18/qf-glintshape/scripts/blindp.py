"""The blind sheet of round 2, after the pattern of the review's blind11.py: today + layer, round 4 + ring + radius 8, the pair with no layer, the pair + layer. python blindp.py -> <OUT>/blind2/c-NN.png and key.json (not opened before the marks are written).
Places: the thirteen; ten where the two arms that matter differ most (log green, mean over 40 px, one a cell of 128 px, by lot from the fifty most: 6 scarab, 4 beetle); five glints of the review's rule by lot (3 and 2). 64 px at 4 times."""
import sys, json, numpy as np, cv2; sys.path.insert(1, 'G:/strehl-work/qf-glintshape/rev'); from blind10_tone import tone; from scipy import ndimage as nd; from common import OUT, window
rng = np.random.default_rng(20261225); N = ('T', 'R', 'P', 'PL'); H = OUT / 'blind2'; H.mkdir(exist_ok=True); PL = [('scarab', o['y'] - 3916, o['x'] - 3584, 'thirteen') for o in json.load(open(OUT / 'ref/thirteen.json'))]; V = {}
for W, a, b in (('scarab', 6, 3), ('beetle', 4, 2)):
    V[W] = [np.load(OUT / W / f'v-{n}.npy', mmap_mode='r') for n in N]; x, y = (np.asarray(V[W][k][..., 1]) for k in (1, 2)); d = nd.uniform_filter(np.abs(np.log((np.maximum(x, 0) + 20) / (np.maximum(y, 0) + 20))), 40); C = []
    for i in range(300, d.shape[0] - 427, 128):
        for j in range(300, d.shape[1] - 427, 128): k = np.unravel_index(d[i:i + 128, j:j + 128].argmax(), (128, 128)); C.append((float(d[i + k[0], j + k[1]]), int(i + k[0]), int(j + k[1])))
    C = sorted(C, reverse=True)[:50]; PL += [(W, *C[k][1:], 'changed') for k in rng.choice(len(C), a, replace=False)]; P = np.load(OUT / f'rev-run/out/{W}-myglints.npz')['P']; PL += [(W, int(P[k][0]), int(P[k][1]), 'glint') for k in rng.permutation(len(P))[:b]]
S = [(p, a) for p in range(len(PL)) for a in range(4)]; rng.shuffle(S); rows = []
for n, (p, a) in enumerate(S): W, i, j, _ = PL[p]; s = np.s_[i - 32:i + 32, j - 32:j + 32]; im = tone(np.asarray(V[W][a][s]).astype(float), np.asarray(V[W][0][s]).astype(float)).repeat(4, 0).repeat(4, 1).astype(np.uint8); im = np.pad(im, ((22, 4), (0, 4), (0, 0))); cv2.putText(im, str(n), (4, 17), 0, .55, (255, 255, 255), 1); rows.append(im)
for s in range(0, len(rows), 12): r = rows[s:s + 12]; r += [np.zeros_like(r[0])] * (12 - len(r)); cv2.imwrite(str(H / f'c-{s // 12:02d}.png'), np.vstack([np.hstack(r[k:k + 4]) for k in (0, 4, 8)])[..., ::-1])
json.dump(dict(places=PL, shown=[[int(a), int(b)] for a, b in S], arms=N), open(H / 'key.json', 'w')); print(len(S), 'crops')
