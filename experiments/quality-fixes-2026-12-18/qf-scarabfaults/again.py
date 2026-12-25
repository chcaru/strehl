"""again.py OUT: the second sort. 23 of the hunter's 67 places drawn by lot (seed 20261224), shuffled, as bare crops under a number only:
A2, then the three single shots of `lost`, or three planes of the kept window. The key goes to OUT.key.json and is opened after the sort."""
import json, os, random, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crop, shots
P = [tuple(p[:2]) for p in json.load(open(HERE + '/hunter.json'))]; random.seed(20261224); L = random.sample(P, 23); json.dump(L, open(sys.argv[1] + '.key.json', 'w'))
C = np.load(crop.O + 'win-colour.npy').astype(np.float32)
for part in range(3):
    rows = []
    for n, (x, y) in list(enumerate(L, 1))[part * 8:part * 8 + 8]:
        s = 64; g = crop.gain(x, y); r = [crop.side('a', x, y, s, g)]; f = crop.O.replace('arr/', 'shots/') + '%d-%d.npz' % (x, y)
        if os.path.exists(f):
            q = np.load(f); m = np.median(q['master'], (0, 1)); a = (q['shot'].shape[0] - s) // 2
            for k in ('before', 'shot', 'after'): v = (q[k].reshape(-1, 3) @ C / 15360).reshape(q[k].shape); r.append(crop.tone((v * (m / np.maximum(np.median(v, (0, 1)), 1e-6)))[a:a + s, a:a + s], g))
        elif 3650 < x < 5340 and 3950 < y < 5880: c, _, _ = shots.cube(x, y, s); k = int(shots.sharp(c).argmax()); r += [crop.tone(c[min(max(q, 0), len(c) - 1)], g) for q in (k - 2, k, k + 2)]
        else: r += [np.zeros((s, s, 3))] * 3
        im = np.ascontiguousarray((np.hstack([np.pad(crop.grow(v, 4), ((0, 4), (0, 4), (0, 0))) for v in r]) * 255 + .5).astype(np.uint8)); crop.label(im, str(n), (6, 26), .9); rows.append(im)
    cv2.imwrite(sys.argv[1] + '-%d.png' % part, np.vstack(rows)[..., ::-1])
