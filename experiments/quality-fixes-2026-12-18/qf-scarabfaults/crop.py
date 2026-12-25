"""crop.py OUT ZOOM SIZE SIDES x,y [x,y ...]: places side by side, one row a place, by plain pixel doubling.

SIDES, letters: a = the finished picture A2; h = the picture that was hunted (Strehl's Develop, its person's settings);
m = the master of A2 (ring-floor-hits); u = the master with no switch set; f = ring-floor; b/c = shots, see shots.py.
x, y are the master's, upright. Masters are shown at one exposure a row, chosen from A2's master alone, so that the
masters of one row can be compared. FAULTS_ARR names the folder that prep.py filled.
"""
import os, sys, numpy as np, cv2
O = os.environ.get('FAULTS_ARR', 'G:/strehl-work/qf-scarabfaults/arr/')
Y0, X0 = 181, -44                                             # A2's own corner in the master: frame.py
N = dict(a='a2', h='hunt', m='ring-floor-hits', u='unset', f='ring-floor', g='glint-off')
A = {}


def arr(k):
    if k not in A: A[k] = np.load(O + N[k] + '.npy', mmap_mode='r')
    return A[k]


def cut(k, x, y, s):
    """[s, s, 3] round x, y; black beyond the edge"""
    q = arr(k); dy, dx = (Y0, X0) if k == 'a' else (0, 0); x, y = x - dx, y - dy; h = s // 2; out = np.zeros((s, s, 3), q.dtype)
    a, b, c, d = max(y - h, 0), min(y - h + s, q.shape[0]), max(x - h, 0), min(x - h + s, q.shape[1])
    if a < b and c < d: out[a - y + h:b - y + h, c - x + h:d - x + h] = q[a:b, c:d]
    return out


def srgb(v):
    v = np.clip(v, 0, 1); return np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)


def tone(v, gain):
    """for the eye only: one gain, a soft shoulder, sRGB"""
    v = np.maximum(v * gain, 0); t = v.max(-1, keepdims=True); return srgb(v / (1 + t) * 1.15)


def gain(x, y, s=300):
    v = np.maximum(cut('m', x, y, s).max(-1), 0); return .9 / max(np.percentile(v, 88), 5e-4)


def side(k, x, y, s, g):
    q = cut(k, x, y, s); return (q / 65535. if k in 'ah' else tone(q, g))


def grow(im, z): return np.repeat(np.repeat(im, z, 0), z, 1)


def label(im, text, at=(3, 13), size=.42):
    cv2.putText(im, text, at, cv2.FONT_HERSHEY_SIMPLEX, size, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, text, at, cv2.FONT_HERSHEY_SIMPLEX, size, (255, 255, 255), 1, cv2.LINE_AA)


def sheet(out, zoom, size, sides, places, columns=1, lift=0.):
    rows = []
    for x, y in places:
        g = gain(x, y); r = []
        for k in sides:
            im = side(k, x, y, size, g)
            if lift: im = np.clip(im * 2 ** (lift / 2.2), 0, 1)
            im = np.ascontiguousarray((grow(im, zoom) * 255 + .5).astype(np.uint8)); label(im, '%s %d,%d' % (k, x, y)); r += [im, np.full((im.shape[0], 4, 3), 90, np.uint8)]
        rows.append(np.hstack(r))
    while len(rows) % columns: rows.append(np.zeros_like(rows[0]))
    big = np.vstack([np.vstack([np.hstack(rows[i:i + columns]), np.full((4, rows[0].shape[1] * columns, 3), 90, np.uint8)]) for i in range(0, len(rows), columns)])
    cv2.imwrite(out, big[..., ::-1]); print(out, big.shape[1], 'x', big.shape[0])


if __name__ == '__main__':
    o, z, s, k = sys.argv[1:5]; sheet(o, int(z), int(s), k, [tuple(map(int, p.split(','))) for p in sys.argv[5:]])
