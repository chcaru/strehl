"""today | the form with the hand's noise | with the merge's own noise, at the blocks where the last two differ most; native, doubled by plain doubling."""
import json, sys, numpy as np, pathlib; from PIL import Image
W = sys.argv[1]; H = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); S = json.load(open(f'G:/strehl-work/qf-pitfit/folds/p3-{W}-pits/fold.json'))['sites']
def up(n):
    p = np.load(H / f'{W}-{n}.npy'); o = np.empty((2 * p.shape[1], 2 * p.shape[2], 3), np.float32)
    for x, (dx, dy, c) in zip(p, S): o[dy::2, dx::2, c] = x
    return np.rot90(o)
a, b, c = map(up, ('today', 'page', 'own-noise')); K = 128; d = np.abs(np.log((np.maximum(b, 0) + 20) / (np.maximum(c, 0) + 20))).mean(-1); h, w = d.shape; sc = [(d[y:y + K, x:x + K].mean(), y, x) for y in range(300, h - 300 - K, K) for x in range(300, w - 300 - K, K)]; sc.sort(reverse=True); rows = []
corner = dict(beetle=(3072, 2560), scarab=(3584, 3916))[W]
for v, y, x in sc[:4]:
    q = [z[y:y + K, x:x + K] for z in (a, b, c)]; t = np.quantile(q[0], .97); g = [(255 * np.clip(np.maximum(z, 0) / t * np.array([2.0, 1, 1.6]) / 1.2, 0, 1) ** (1 / 2.2)).astype(np.uint8).repeat(3, 0).repeat(3, 1) for z in q]; rows.append(np.concatenate(g, 1)); print('block at', x + corner[0], y + corner[1], 'mean log difference %.3f' % v)
Image.fromarray(np.concatenate(rows[:3])).save(H / f'{W}-own.png')
