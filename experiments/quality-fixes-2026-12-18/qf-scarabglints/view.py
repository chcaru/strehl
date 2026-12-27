"""python -B view.py <window> <out.png> <side> <zoom> <stops> <x,y[,plane]> ...    single shot, cure, `on` alone, `on` with `whole`, the mix of that, and the cure with the mask's edge"""
from base import *
import mask as M

name, out, side, zoom, stops, places = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), [tuple(map(int, p.split(','))) for p in sys.argv[6:]]
w = window(name); inner = arms.place(name, 256); (x0, y0), (x1, y1) = w.where(0, 0), inner.where(0, 0); h, wd = inner.shape
on = np.load(G / 'out' / f'{ON}-{name}.npy', mmap_mode='r'); was = np.load(G / 'out' / f'on-{name}.npy', mmap_mode='r'); cure = strip(MASTER['cure'], y1, x1, h, wd); s = shots(name); c = Cells(w); pair = s['pair']
m = np.load(G / 'out' / 'to-scarab.npy') if (G / 'out' / 'to-scarab.npy').exists() else None
if m is None:
    a, f = (np.load(OLD / 'out' / f'arm-scarab-3-{q}-rgb.npy', mmap_mode='r')[::9, ::9].reshape(-1, 3).astype(float) for q in ('m-today', 'f-today'))
    ok = (a.max(1) < 8000) & (a.max(1) > 20); a, f = a[ok], f[ok]; g = 1 / a.max(1, keepdims=True); m = np.linalg.lstsq(a * g, f * g, rcond=None)[0].astype(np.float32); np.save(G / 'out' / 'to-scarab.npy', m)
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
rows, p = [], side // 2
for x, y, *pl in places:
    x, y = min(max(x, x1 + p), x1 + wd - p), min(max(y, y1 + p), y1 + h - p)          # the crop stays in the place
    k = pl[0] if pl else int(pair[y // CELL - c.i0, x // CELL - c.j0]); q = np.s_[y - y0 - p:y - y0 + p, x - x0 - p:x - x0 + p]; b = 60
    big = np.s_[max(0, y - y1 - p - b):y - y1 + p + b, max(0, x - x1 - p - b):x - x1 + p + b]; cut = np.s_[y - y1 - p - big[0].start:, x - x1 - p - big[1].start:]
    O, C = np.array(on[big]), cure[big]; mk = M.rule(O, C); X = M.mix(O, C, mk); t = [np.asarray(w.planes[k][q], np.float32) @ m] + [v[cut][:side, :side] for v in (C, np.array(was[big]), O, X)]
    white = min(max(float(np.quantile(t[0].max(2), .985)), .004), 1.5) / 2 ** stops
    t = [(np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1].copy() for v in t]
    t = [cv2.resize(v, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST) for v in [*t, t[1]]]
    e = cv2.resize((mk[cut][:side, :side] > .5).astype(np.uint8), None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
    cv2.drawContours(t[5], cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1)
    row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((18, row.shape[1], 3), np.uint8)
    for i, l in enumerate([f'{x},{y} plane {k}', 'cure', 'on alone', 'on, whole', 'mix', 'mask']):
        cv2.putText(bar, l, (4 + i * (side * zoom + 4), 13), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    rows += [bar, row]
cv2.imwrite(out, np.vstack(rows)); print(out, np.vstack(rows).shape)
