"""crops.py OUT.png SIDE ZOOM FILE,FILE,... NAME:row,col ...: the same places of several upright full-size pictures, a column each.

Files are the finished ones (TIFF 16 bit, JPEG, PNG) at the master's scale, upright or lying (turned here). FILE@DY,DX says
where the master's upright (0, 0) lies in that file. 'master' shows the master itself, 2 stops up with a plain shoulder."""
import numpy as np, tifffile, cv2, sys, os
from place import D
SPOTS = dict(claw=(8850, 3170), tip=(1850, 5700), flash=(3700, 3050), pits=(4300, 2300), dark=(5200, 4300), head=(1420, 2900), eye=(1430, 2620),
             shield=(1850, 3100), leg=(4500, 4700), knee=(6350, 5000), hair=(2520, 2350), foot=(8300, 2050), tail=(6700, 3200), seam=(5400, 3150),
             scut=(2560, 3100), spur=(6950, 4300), fore=(700, 2250), silver=(3500, 2400))


def load(f):
    f, _, o = f.partition('@'); dy, dx = map(int, o.split(',')) if o else (0, 0)
    if f == 'master': return np.load(D + 'up.npy', mmap_mode='r'), 0, 0
    if not os.path.exists(f): f = D + 'out/' + f
    im = tifffile.memmap(f, mode='r') if f.endswith(('.tif', '.tiff')) else cv2.imread(f)[..., ::-1]
    if im.shape[1] > im.shape[0]: im = np.rot90(im, 1)
    return im, dy, dx


def cut(L, y, x, s):
    im, dy, dx = L; y, x = y + dy, x + dx; c = np.array(im[max(y, 0):y + s, max(x, 0):x + s])
    if c.dtype == np.uint16: c = (c >> 8).astype(np.uint8)
    if c.dtype == np.float32:
        c = np.maximum(c * 4, 0); m = c.max(-1, keepdims=True) + 1e-9; c = np.clip(c * (1 / (1 + m) * (1 + m / 64)), 0, 1)
        c = (np.where(c < .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)
    return cv2.copyMakeBorder(c, 0, s - c.shape[0], 0, s - c.shape[1], cv2.BORDER_CONSTANT)


if __name__ == '__main__':
    a = sys.argv; s, z = int(a[2]), int(a[3]); F = [load(f) for f in a[4].split(',')] if '@' not in a[4] else [load(f) for f in a[4].split(';')]
    rows = []
    for p in a[5:]:
        n, _, q = p.partition(':'); y, x = map(int, q.split(',')) if q else SPOTS[n]
        r = []
        for L in F:
            c = cv2.resize(cut(L, y, x, s), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST); r += [c, np.full((s * z, 4, 3), 70, np.uint8)]
        r = np.hstack(r[:-1]); cv2.putText(r, '%s %d,%d' % (n, y, x), (6, 16), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); rows += [r, np.full((4, r.shape[1], 3), 70, np.uint8)]
    cv2.imwrite(a[1], np.vstack(rows[:-1])[..., ::-1])

