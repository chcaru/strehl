"""The blind sheet: twelve places fixed beforehand, baseline and cure 2, left and right by lot. A row: left and right at native size (128 px), then the same two with every pixel drawn 4 x 4.
One brightness a row, the same for both sides. The order of the rows is by lot too. The key goes to its own file."""
import json, secrets, numpy as np, replay as r, cv2
from bench.detail import picture
D = r.pathlib.Path('C:/strehl-scratch/impl/wt/qf-pitdiscs/experiments/quality-fixes-2026-12-18/qf-pitdiscs'); P = json.load(open(r.G / 'out/places.json')); rng = secrets.SystemRandom(); names = list(P); rng.shuffle(names); key = []; rows = []
a = {n: np.load(r.G / f'out/{f}.npy', mmap_mode='r') for n, f in (('baseline', 'my-rule'), ('cure', 'c2'))}
for q, n in enumerate(names, 1):
    x, y = P[n][0] - 3072, P[n][1] - 2560; s = np.s_[y - 64:y + 64, x - 64:x + 64]; o = ['baseline', 'cure']; rng.shuffle(o)
    top = float(np.clip(5 * np.median(a['baseline'][s][..., 1]), 150, 6000)); i = [picture(np.asarray(a[k][s]) * np.array([2, 1, 1.6]), 0, top) for k in o]; line = lambda w: np.full((512, w, 3), 90, np.uint8)
    nat = np.full((512, 128 * 2 + 8, 3), 90, np.uint8); nat[192:320, :128], nat[192:320, 136:] = i; big = [v.repeat(4, 0).repeat(4, 1) for v in i]; row = np.concatenate([line(60), nat, line(12), big[0], line(8), big[1]], 1).copy(); cv2.putText(row, str(q), (6, 270), 0, 1.2, (255, 255, 255), 2); rows += [row, np.full((8, row.shape[1], 3), 90, np.uint8)]
    key.append({'row': q, 'place': n, 'x': P[n][0], 'y': P[n][1], 'left': o[0], 'right': o[1], 'white at DN': top})
for k in range(3): cv2.imwrite(str(D / f'blind-{k + 1}.png'), np.concatenate(rows[8 * k:8 * k + 8], 0)[..., ::-1])
json.dump(key, open(D / 'blind-key.json', 'w'), indent=1); print('kept')
