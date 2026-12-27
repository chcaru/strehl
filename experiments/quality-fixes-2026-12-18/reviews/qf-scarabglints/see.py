"""python see.py OUT.png side zoom stops window:x,y[:plane] ...     one framing and one display a row: the single sharp shot through the same finish (no glint
layer), the cure's whole master, `on` with `whole`, the mix, the mix with the mask's edge. White: the shot's brightest 1.5 %, less the stops."""
from rv import *
P = {n: np.load(R / f'out/pairs-{n}.npz') for n in NAMES}


def plane(name, x, y):
    d = P[name]; k = np.argmin((d['X'] - x) ** 2 + (d['Y'] - y) ** 2); return int(d['pair'][k])


def shot(name, w, k):
    """One plane, finished as the merges are, without the layer that would lay other planes over it. Kept."""
    f = R / 'out' / f'shot-{name}-{k}.npy'
    if not f.exists():
        np.save(f, finished(name, w, np.array(w.planes[k], np.float32), AFTER | {'STREHL_GLINT_LAYER': 'off'}).astype(np.float16))
    return np.load(f, mmap_mode='r')


def codes(v, white): return (np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)


if __name__ == '__main__':
    out, side, zoom, stops = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); rows, had = [], {}
    for a in sys.argv[5:]:
        name, xy, *pl = a.split(':'); x, y = map(int, xy.split(','))
        if name not in had:
            w = inner(name); x0, y0 = w.where(0, 0); had[name] = (w, x0, y0)
        w, x0, y0 = had[name]; h, wd = w.shape; p = side // 2; x, y = min(max(x, x0 + p), x0 + wd - p), min(max(y, y0 + p), y0 + h - p); k = int(pl[0]) if pl else plane(name, x, y)
        s = np.s_[y - y0 - p:y - y0 + p, x - x0 - p:x - x0 + p]; on, m = np.load(HIS / f'both2-{name}.npy', mmap_mode='r')[s], np.load(R / 'out' / f'mask-{name}.npy', mmap_mode='r')[s]
        cure = cut(MASTER['cure'], y - p, x - p, side, side); S = np.asarray(shot(name, w, k)[s], np.float32); t = [S, cure, on, M.mix(on, cure, m)]
        white = min(max(float(np.quantile(S.max(2), .985)), .004), 1.5) / 2 ** stops
        t = [cv2.resize(codes(v, white)[..., ::-1], None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST) for v in t]; t.append(t[3].copy())
        e = cv2.resize((m > .5).astype(np.uint8), None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST); cv2.drawContours(t[4], cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1)
        row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((16, row.shape[1], 3), np.uint8)
        for i, l in enumerate((f'{name[-1]}: {x},{y} plane {k}', 'cure', 'on+whole', 'MIX', 'mask edge')): cv2.putText(bar, l, (4 + i * (side * zoom + 4), 12), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        rows += [bar, row]
    q = np.vstack(rows); cv2.imwrite(out, q); print(out, q.shape)
