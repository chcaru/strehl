"""Crops of round 2, true pixels three times, one framing and one tone a row: python owner2.py -> ../round-2/glints-and-hairs.png, made-hairs.png, dragonfly.png"""
import json, numpy as np, cv2, see
from common import OUT, window
from plant import planted
def sheet(W, rows, cols, out, h=32, k=3, w=None):
    w = w or window(W); X, Y = window('scarab' if W == 'cross' else W).where(0, 0); V = {n: np.load(OUT / W / f, mmap_mode='r') for n, f in cols.items()}; S = []
    for x, y, q in rows:
        c = [see.cut(v, x, y, h, X, Y) for v in (w.planes[q], *V.values())]; im = see.tone(*c); S.append(np.hstack([np.pad(i.astype(np.uint8).repeat(k, 0).repeat(k, 1), ((0, 4), (0, 6), (0, 0))) for i in im]))
    S = np.vstack([np.zeros((24, S[0].shape[1], 3), np.uint8)] + S).copy()
    for i, t in enumerate(['one sharp shot', *cols]): cv2.putText(S, t, (3 + i * (2 * h * k + 6), 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(out), S[..., ::-1]); print(out, S.shape)
w = window('scarab'); X, Y = w.where(0, 0); E = np.load(OUT / 'scarab/held3.npy', mmap_mode='r'); H = E.shape[1:]
def plane(x, y): m = np.rot90(np.arange(H[0] * H[1]).reshape(H), w.turn); t = m[(y - Y) // 16, (x - X) // 16]; return int(np.asarray(E[:, t // H[1], t % H[1]]).argmax())
hairs = [(4240, 4515, plane(4236, 4521)), (4266, 4286, plane(4286, 4278))]; print(hairs)
sheet('scarab', [(3960, 4561, 142), (4137, 4517, 140), (3889, 5698, 142), (4143, 4786, 140), *hairs], {"today": 'v-T.npy', "round 4 + ring + 8": 'v-R.npy', "round 1": 'v-form.npy', "round 2": 'v-P.npy'}, '../round-2/glints-and-hairs.png')
P = json.load(open(OUT / 'ref/cross.json')); sheet('cross', [(X + P[i]['floor'][1], Y + P[i]['floor'][0], P[i]['plane'] - P[i]['nearer']) for i in (3, 5, 7, 9)], {'merge today': 'today.npy', 'today with its layer': 'v-T.npy', 'round 4 + ring + 8': 'v-R.npy', 'round 2': 'v-P.npy'}, '../round-2/made-hairs.png', w=planted('cross'))
G = {(g['x'], g['y']): g['plane'] for g in json.load(open(OUT / 'ref/dragonfly-glints.json'))}; sheet('dragonfly', [(x, y, G[x, y]) for x, y in ((2732, 3231), (2744, 3232))], {'merge today': 'today.npy', 'today with its layer': 'v-T.npy', 'round 1': 'v-form.npy', 'round 2': 'v-P.npy'}, '../round-2/dragonfly.png')
