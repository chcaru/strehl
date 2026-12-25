"""Line H. python blind.py make <window> <form> <other>: single crops, today's or the form's, with no name on them, by lot -> blind/<window>/NN.png and key.json (not looked at before the answers). `other` is the plane list.
Places: the thirteen (scarab), then ten a window where the form changed most, one in each 128 px cell, by lot among the fifty most changed. Every place is shown twice, once of each picture, far apart."""
import sys, json, numpy as np, cv2, see
from common import OUT, window
from scipy import ndimage as nd
_, W, n = sys.argv[1:4]; D = OUT / W; w = window(W); X, Y = w.where(0, 0); A = np.load(D / 'today.npy'); V = np.load(D / f'v-{n}.npy'); rng = np.random.default_rng(int(sys.argv[4])); e = 684 if W == 'dragonfly' else 300
d = nd.uniform_filter(np.abs(np.log((V[..., 1] + 20) / (A[..., 1] + 20))), 40); C = []
for i in range(e, d.shape[0] - e - 127, 128):
    for j in range(e, d.shape[1] - e - 127, 128): k = np.unravel_index(d[i:i + 128, j:j + 128].argmax(), (128, 128)); C.append((d[i + k[0], j + k[1]], X + j + k[1], Y + i + k[0]))
C.sort(reverse=True); C = C[:50]; P = [(o['x'], o['y'], 'thirteen') for o in json.load(open(OUT / 'ref/thirteen.json'))] if W == 'scarab' else []; P += [(int(C[q][1]), int(C[q][2]), 'changed') for q in rng.choice(len(C), 10, replace=False)]
S = [(p, a) for p in range(len(P)) for a in (0, 1)]; rng.shuffle(S); F = OUT / 'blind' / W; F.mkdir(parents=True, exist_ok=True); rows = []
for q, (p, a) in enumerate(S):
    x, y, _ = P[p]; h = 40; c = np.asarray((V if a else A)[y - Y - h:y - Y + h, x - X - h:x - X + h]); m = np.asarray(A[y - Y - h:y - Y + h, x - X - h:x - X + h]); im = see.tone(m, c)[1].repeat(3, 0).repeat(3, 1); im = np.pad(im, ((26, 6), (0, 6), (0, 0))).astype(np.uint8); cv2.putText(im, str(q), (4, 20), 0, .6, (255, 255, 255), 1); rows.append(im)
for s in range(0, len(rows), 8): R = rows[s:s + 8]; R += [np.zeros_like(R[0])] * (8 - len(R)); cv2.imwrite(str(F / f's{s // 8}.png'), np.vstack([np.hstack(R[:4]), np.hstack(R[4:])])[..., ::-1])
json.dump(dict(form=n, places=P, shown=[[int(p), int(a)] for p, a in S]), open(F / 'key.json', 'w')); print(W, len(S), 'crops')
