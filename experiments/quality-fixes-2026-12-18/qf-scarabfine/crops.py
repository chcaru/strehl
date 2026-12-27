"""Crops at the picture's own pixels, one display for all: python -B crops.py <window> <out.png> <side> <arms, by comma> <x,y[,plane]> ...
Columns: the sharp single shot of the middle cell, its neighbour, then the arms ('rgb' files). Colour by the whole render's own matrix, white
set by the first shot of each row, the sRGB curve, nothing smoothed or sharpened. Whole numbers of times larger only by `ZOOM`."""
from common import *
import arms

name, out, side, files, places = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4].split(','), [tuple(map(int, p.split(','))) for p in sys.argv[5:]]
ZOOM = int(os.environ.get('ZOOM', '1')); w = window(name); inner = arms.place(name, 256); c = Cells(w); f = G / 'out' / f'skin-{name}.npz'; pair = np.load(f)['pair']
(x0, y0), (x1, y1) = w.where(0, 0), inner.where(0, 0); h = side // 2
pictures = [np.load(arms.path(name, q + '-rgb'), mmap_mode='r') for q in files]
m, f0 = (np.load(arms.path(name, q), mmap_mode='r')[::9, ::9].reshape(-1, 3).astype(float) for q in ('m-today-rgb', 'f-today-rgb'))
m, f0 = (v[(m.max(1) < 8000) & (m.max(1) > 20)] for v in (m, f0)); g = 1 / m.max(1, keepdims=True)
to = np.linalg.lstsq(m * g, f0 * g, rcond=None)[0].astype(np.float32)          # the camera's colours to the picture's, for the single shots
print('colours: middle miss', np.round(np.median(np.abs(m @ to - f0) / f0.max(1, keepdims=True)), 4))
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
rows = []
for x, y, *pl in places:
    k = pl[0] if pl else int(pair[y // CELL - c.i0, x // CELL - c.j0]); s = np.s_[y - y0 - h:y - y0 + h, x - x0 - h:x - x0 + h]; r = np.s_[y - y1 - h:y - y1 + h, x - x1 - h:x - x1 + h]
    t = [np.asarray(w.planes[q][s], np.float32) @ to for q in (k, k + 1)] + [np.array(p[r], np.float32) for p in pictures]
    white = max(float(np.quantile(t[0].max(2), .985)), .004)
    t = [(np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1] for v in t]
    t = [cv2.resize(v, None, fx=ZOOM, fy=ZOOM, interpolation=cv2.INTER_NEAREST) for v in t]
    row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((18, row.shape[1], 3), np.uint8)
    for q, label in enumerate([f'{x},{y} plane {k}', f'plane {k + 1}'] + files):
        cv2.putText(bar, label, (4 + q * (side * ZOOM + 4), 13), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    rows += [bar, row]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444] if out.endswith('jpg') else []); print(out, np.vstack(rows).shape, 'white of the last row', round(white, 4), 'of full light')
