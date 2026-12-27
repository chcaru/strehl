"""Places of the two finished pictures side by side, old then new: python -B finished-view.py <work folder> <out.png> <times> <stops brighter> x,y,half ...   x, y of the merge"""
from base import *
Z = pathlib.Path(sys.argv[1]); A, B = np.load(Z / 'old.npy', mmap_mode='r'), np.load(Z / 'new.npy', mmap_mode='r'); S, up = int(sys.argv[3]), 2 ** float(sys.argv[4]); rows, line, wide = [], [], 0
for a in sys.argv[5:]:
    x, y, r = (int(v) for v in a.split(',')); X, Y = x + 44, y - 181; t = []
    for p in (A, B):
        v = np.zeros((2 * r, 2 * r, 3), np.float32); y0, x0 = max(0, Y - r), max(0, X - r); c = np.asarray(p[y0:Y + r, x0:X + r], np.float32) / 65535; v[y0 - Y + r:y0 - Y + r + c.shape[0], x0 - X + r:x0 - X + r + c.shape[1]] = c
        t.append(cv2.resize((np.clip(v * up ** (1 / 2.2), 0, 1) * 255).round().astype(np.uint8)[..., ::-1], None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST))
    im = np.pad(np.hstack([np.pad(q, ((0, 0), (0, 3), (0, 0))) for q in t]), ((0, 16), (0, 6), (0, 0))); cv2.putText(im, a, (2, im.shape[0] - 4), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    if wide + im.shape[1] > 1700 and line: rows.append(line); line, wide = [], 0
    line.append(im); wide += im.shape[1]
rows.append(line); W = max(sum(i.shape[1] for i in l) for l in rows); out = []
for l in rows: h = max(i.shape[0] for i in l); r = np.hstack([np.pad(i, ((0, h - i.shape[0]), (0, 0), (0, 0))) for i in l]); out.append(np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0))))
cv2.imwrite(sys.argv[2], np.vstack(out))
