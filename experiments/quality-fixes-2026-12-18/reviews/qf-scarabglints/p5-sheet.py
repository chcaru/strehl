"""The finished picture: shot, cure, mix, mask edge. python p5-sheet.py OUT side zoom share window:x,y[:plane] ..."""
from fin import *
from see import shot, plane
from importlib import import_module
out, side, zoom, f = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); rows = []
def eight(v):
    if f == 1: return (v >> 8).astype(np.uint8)
    q = v.astype(np.float32) / 65535; q = np.where(q < .04045, q / 12.92, ((q + .055) / 1.055) ** 2.4); return (np.clip(curve(cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)), 0, 1) * 255 + .5).astype(np.uint8)
for a in sys.argv[5:]:
    name, xy, *pl = a.split(':'); x, y = map(int, xy.split(',')); w = inner(name); x0, y0 = w.where(0, 0); h, wd = w.shape; p = side // 2 + 44; x, y = min(max(x, x0 + p), x0 + wd - p), min(max(y, y0 + p), y0 + h - p); k = int(pl[0]) if pl else plane(name, x, y); p = side // 2
    m = np.load(R / f'out/mask-{name}.npy', mmap_mode='r')[y - y0 - p:y - y0 + p, x - x0 - p:x - x0 + p]; t = [owner(shot(name, w, k), x0, y0, x - p, y - p, side, side), part('cure', x - p, y - p, side, side), part('stand', x - p, y - p, side, side)]
    t = [cv2.resize(eight(v)[..., ::-1], None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST) for v in t]; t.append(t[2].copy()); e = cv2.resize((np.asarray(m) > .5).astype(np.uint8), t[0].shape[1::-1], interpolation=cv2.INTER_NEAREST); cv2.drawContours(t[3], cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1)
    row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((16, row.shape[1], 3), np.uint8)
    for i, l in enumerate((f'{name[-1]}: {x},{y} plane {k}', 'cure, finished', 'MIX, finished', 'mask edge')): cv2.putText(bar, l, (4 + i * (t[0].shape[1] + 4), 12), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    rows += [bar, row]
q = np.vstack(rows); cv2.imwrite(out, q); print(out, q.shape)
