"""By eye: the single sharp shot, the chosen picture, the cure through the same finish, the trial; ten touched places by lot in the windows (seed 2802), A2 light, 4:1. And the seam and band where scarab-1 holds them."""
from fin8 import *
from see import shot, plane
mm = np.load(R / 'out/mask-file.npy', mmap_mode='r'); V = [np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('chosen', 'same', 'new')]; L = [v for v in json.load(open(R / 'out/twenty.json'))['all']]; rng = np.random.default_rng(2802); some = [L[k] for k in rng.permutation(len(L))[:9]] + [[2190, 'scarab-1', 5106, 5742], [0, 'scarab-1', 5080, 5480], [2281, 'scarab-2', 1928, 2519]]; rows = []; p = 34
some = [[0, 'scarab-2', 1980, 2460], [0, 'scarab-2', 2340, 2540], [0, 'scarab-2', 1980, 2540], [0, 'scarab-3', 3380, 2700], [0, 'scarab-2', 2460, 3340], [0, 'scarab-2', 2140, 3660], [0, 'scarab-2', 2060, 2460], [0, 'scarab-2', 2140, 2820]]
for px, name, x, y in some:
    w = inner(name); (x0, y0), (h, wd) = w.where(0, 0), w.shape; x, y = min(max(x, x0 + p), x0 + wd - p), min(max(y, y0 + p), y0 + h - p); k = plane(name, x, y); s = np.s_[y - 181 - p:y - 181 + p, x + 44 - p:x + 44 + p]
    t = [owner(shot(name, w, k), x0, y0, x - p, y - p, 2 * p, 2 * p, 'new'), *(np.asarray(v[s]) for v in V)]; t = [cv2.resize((v >> 8).astype(np.uint8)[..., ::-1], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) for v in t]
    r = np.hstack([np.pad(v, ((0, 2), (0, 3), (0, 0))) for v in t]); b = np.zeros((15, r.shape[1], 3), np.uint8); cv2.putText(b, f'{x},{y} plane {k}: shot | chosen | cure same finish | trial', (2, 11), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); rows.append(np.vstack([b, r]))
cv2.imwrite(str(R / 'look/farther.png'), np.vstack([np.hstack([rows[i], np.zeros((len(rows[0]), 10, 3), np.uint8), rows[i + 1]]) for i in range(0, len(rows), 2)]))
