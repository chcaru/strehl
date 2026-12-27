"""Pieces in doubt, three times as large and 2.5 stops brighter: python -B doubts.py <folder of the mix> <folder for the sheets> <numbers or x,y,w,h ...>
Cure and mix as on the other sheets; cure and mix brighter; the last with the mask's edge."""
from base import *
import csv

folder, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); m = np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1); H, W = m.shape; S = 3
rows = {r['number']: r for r in csv.DictReader(open(folder / 'pieces/pieces.csv', encoding='utf-8'))}
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055); show = lambda v, white: (np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1]
page, X, Y, tall, k = np.zeros((1500, 1500, 3), np.uint8), 0, 0, 0, 0
for q in sys.argv[3:]:
    if ',' in q: cx, cy, w, h = map(int, q.split(','))
    else: r = rows[q]; cx, cy, w, h = int(r['x']), int(r['y']), min(int(r['wide']) + 20, 98), min(int(r['high']) + 20, 160)
    a, b = max(0, cx - w // 2), max(0, cy - h // 2); c, v = (strip(f, b, a, h, w) for f in (MASTER['cure'], folder / 'master.tiff')); white = min(max(float(np.quantile(c.max(2), .985)), .01), 1.5)
    t = [cv2.resize(show(p, z), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST) for p, z in ((c, white), (v, white), (c, white / 5.7), (v, white / 5.7), (v, white / 5.7))]; e = t[-1].copy()
    cv2.drawContours(e, cv2.findContours(cv2.resize((np.ascontiguousarray(m[b:b + h, a:a + w]) >= 128).astype(np.uint8), None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t[-1] = e
    im = np.pad(np.hstack([np.pad(p, ((0, 0), (0, 2), (0, 0))) for p in t]), ((0, 15), (0, 0), (0, 0))); cv2.putText(im, f'{q}: {cx},{cy}', (1, im.shape[0] - 4), 0, .36, (255, 255, 255), 1, cv2.LINE_AA); hh, ww = im.shape[:2]
    if X + ww > 1500: X, Y, tall = 0, Y + tall + 4, 0
    if Y + hh > 1500: cv2.imwrite(str(out / f'doubt-{k:02}.png'), page); page[:] = 0; k += 1; X = Y = tall = 0
    page[Y:Y + hh, X:X + ww] = im[:, :1500 - X]; X += ww + 8; tall = max(tall, hh)
cv2.imwrite(str(out / f'doubt-{k:02}.png'), page); print(k + 1, 'sheets')
