"""Lights that the new file adds (u13), against all planes of the kept windows. The height over its ring in the root of the light within 1 px, each colour, highest over all planes (mean of three) with its plane, beside the newer merge
and the merge without the grid. The largest is shown at 8 times: newer | no grid | new | the two merges | the plane where it stands highest and the sharpest planes round it. And the two places without a shot: newer | no grid | new | two merges."""
from base3 import *
import tifffile
M = [np.rot90(tifffile.memmap(p, mode='r'), 1) for p in ('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', F / 'green-scarab-CANDIDATE-no-grid/merge/master.tiff')]; V = [arr(q) for q in (NEWER, NOGRID, BOTH)]
cubes = [(n, k, q[k]) for n in WINDOWS for q in [np.load(O / f'cubes-{n}.npz')] for k in q.files]; h = 11; t = []
for x, y in ((2606, 2824), (3111, 2637), (2902, 2204), (4060, 5255), (1730, 2614), (2565, 2985), (4074, 5280), (3110, 5583), (3359, 5708), (3122, 5583), (2137, 4708)):
    f = [crop(v, x, y, h) for v in V]; ref = f[0].reshape(-1, 3).mean(0); m = [np.sqrt(np.maximum(np.array(v[y - h:y + h + 1, x - h:x + h + 1], np.float32), 0)) for v in M]; g = ref / m[0].reshape(-1, 3).mean(0); cells = f + [np.clip(q * g, 0, 255) for q in m]; w = f'{x},{y} newer {height(V[0], x, y).round().astype(int).tolist()} new {height(V[2], x, y).round().astype(int).tolist()}'
    best = min(((np.hypot(*(np.array(list(map(int, k.split(',')))) - (x, y))), n, k, q) for n, k, q in cubes), key=lambda e: e[0])
    if best[0] <= 24 - h:
        cx, cy = map(int, best[2].split(',')); i, j = y - cy + 24, x - cx + 24; a = np.float32(best[3]); x0, y0 = base.CORNER[best[1]]; b = np.load(A / f'out/base-{best[1]}.npy', mmap_mode='r'); s = np.s_[y - h:y + h + 1, x - h:x + h + 1]; k = float(np.sqrt(np.asarray(b[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1]).mean() / np.square(m[0]).mean()))
        top = lambda p, u, v: ff(p)[u - 1:u + 2, v - 1:v + 2].max((0, 1)); tp = np.array([top(a[max(z - 1, 0):z + 2].mean(0), i, j) for z in range(len(a))]); w += f' | light newer {(top(m[0] * k, h, h)).round(1).tolist()} no grid {(top(m[1] * k, h, h)).round(1).tolist()} best plane {tp.max(0).round(1).tolist()} at {tp.argmax(0).tolist()}'
        for z in (int(tp[:, 1].argmax()), 122, 126, 130, 134): p = a[max(z - 1, 0):z + 2].mean(0)[i - h:i + h + 1, j - h:j + h + 1]; cells.append(np.clip(p * (ref / p.reshape(-1, 3).mean(0)), 0, 255))
        if (x, y) == (2606, 2824): print('green height by plane 100..145', tp[100:146, 1].round(1).tolist())
    print(w); t.append(tile(cells, w, 7))
sheet('u14', t)
