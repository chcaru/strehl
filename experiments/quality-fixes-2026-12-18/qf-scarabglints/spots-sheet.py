"""The candidates of spots.py, cure beside mix, 4 times as large: python -B spots-sheet.py <folder of the mix> <folder for the sheets>
violet: ordered by how plainly they show, the root of the light of red or blue over that of green, summed; `V`: blue over green where the cure is not blue, `R`: red."""
from base import *
import json
folder, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True, parents=True); F = json.loads((folder / 'spots.json').read_text()); m = np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1); root = lambda v: np.sqrt(np.maximum(v, 0))
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055); show = lambda v, white: (np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1]
cut = lambda x, y, r: [strip(f, y - r, x - r, 2 * r + 1, 2 * r + 1) for f in (MASTER['cure'], folder / 'master.tiff')]; rows = []
for x, y, px, r in F['violet']:
    c, v = cut(x, y, min(r + 1, 9)); q = (v[..., 1] < .5 * cv2.erode(c[..., 1], np.ones((5, 5), np.uint8))) & (np.maximum(v[..., 0], v[..., 2]) > 1.25 * np.maximum(v[..., 1], 0))
    e = root(v.max(2)) - root(v[..., 1]); kind = 'V' if (v[..., 2] - v[..., 0])[q].sum() > 0 or ((v[..., 2] > 1.25 * v[..., 1]) & q).sum() > .3 * q.sum() else 'R'
    if kind == 'V' and (c[..., 2] > 1.1 * c[..., 1])[q].mean() > .5: kind = 'B'
    rows.append((float(e[q].sum()), kind, x, y, px, r))
rows.sort(reverse=True); json.dump(rows, open(folder / 'violet.json', 'w')); print({k: sum(q[1] == k for q in rows) for k in 'VRB'}); sheets = [('violet', [q for q in rows if q[1] == 'V'][:70]), ('blue', [q for q in rows if q[1] == 'B'][:14]), ('red', [q for q in rows if q[1] == 'R'][:42]), ('flat', [(0., 'F', *q) for q in F['flat']]), ('pale', [(0., 'P', *q) for q in F['pale'][:70]])]
for name, some in sheets:
    page = np.zeros((1500, 1500, 3), np.uint8)
    for i, (e, k, x, y, px, r) in enumerate(some):
        H = 13; c, v = cut(x, y, H); white = min(max(float(np.quantile(c.max(2), .9)), .02), 1.2); t = [cv2.resize(show(q, z), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) for q, z in ((c, white), (v, white))]
        im = np.pad(np.hstack([np.pad(q, ((0, 0), (0, 2), (0, 0))) for q in t]), ((0, 13), (0, 0), (0, 0)))[:, :212]; cv2.putText(im, f'{i}{k} {x},{y} r{r} {e:.1f}', (0, im.shape[0] - 3), 0, .34, (255, 255, 255), 1, cv2.LINE_AA); b, a = divmod(i, 7); page[b * 123:b * 123 + im.shape[0], a * 213:a * 213 + im.shape[1]] = im
    cv2.imwrite(str(out / f'spots-{name}.png'), page)
