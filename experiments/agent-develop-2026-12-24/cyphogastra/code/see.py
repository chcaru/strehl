"""The eye: files opened again, never previews.

    python see.py out.png whole LONG file [file ...]            whole pictures, area-averaged in linear light, side by side
    python see.py out.png crop SIZE ZOOM x,y file [file ...]    native crops (centre x,y); more places with +x,y; a row a place
"""
import sys
import cv2, numpy as np, tifffile


def dec(x): return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4).astype(np.float32)
def enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def load(f):
    if f.endswith('.jpg') or f.endswith('.png'): return cv2.imread(f, cv2.IMREAD_UNCHANGED)[..., ::-1]
    try: return tifffile.memmap(f, mode='r')
    except ValueError: return tifffile.imread(f)


def small(a, long):
    k = max(1, max(a.shape[:2]) // (long * 2)); mx = np.iinfo(a.dtype).max
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    o = np.concatenate([dec(a[y:y + 64 * k][:h - y, :w].astype(np.float32) / mx).reshape(-1, k, w // k, k, 3).mean((1, 3)) for y in range(0, h, 64 * k)])
    s = long / max(o.shape[:2])
    return enc(cv2.resize(o, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))


if __name__ == '__main__':
    out, mode, a = sys.argv[1], sys.argv[2], sys.argv[3:]
    if mode == 'whole':
        ims = [small(load(f), int(a[0])) for f in a[1:]]
        o = np.hstack([np.pad(i, ((0, 0), (0, 8), (0, 0)), constant_values=.4) for i in ims])
    elif mode == 'part':                                                      # part x,y,w,h LONG file ...
        x, y, w, h = map(int, a[0].split(',')); r = [small(np.asarray(load(f)[y:y + h, x:x + w]), int(a[1])) for f in a[2:]]
        o = np.hstack([np.pad(i, ((0, 0), (0, 8), (0, 0)), constant_values=.4) for i in r]).copy()
        s = int(a[1]) / max(w, h)
        for i in range(0, w, 500): cv2.putText(o, str(x + i), (int(i * s), 10), 0, .35, (1, 1, 0), 1)
        for i in range(0, h, 500): cv2.putText(o, str(y + i), (0, int(i * s) + 10), 0, .35, (1, 1, 0), 1)
    else:
        n, z, places, files = int(a[0]), int(a[1]), [], a[2:]
        places = [tuple(map(int, p.split(','))) for p in files[0].split('+')]
        rows = []
        for x, y in places:
            r = []
            for f in files[1:]:
                m = load(f); x0 = min(max(x - n // 2, 0), m.shape[1] - n); y0 = min(max(y - n // 2, 0), m.shape[0] - n)
                c = np.asarray(m[y0:y0 + n, x0:x0 + n]) / np.iinfo(m.dtype).max
                r.append(np.pad(c.repeat(z, 0).repeat(z, 1), ((0, 6), (0, 6), (0, 0)), constant_values=.4))
            rows.append(np.hstack(r))
        o = np.vstack(rows)
    cv2.imwrite(out, (o[..., ::-1] * 255 + .5).astype(np.uint8), [1, 92])

