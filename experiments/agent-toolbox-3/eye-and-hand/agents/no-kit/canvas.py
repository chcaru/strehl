"""canvas.py: master -> upright canvas (float32, scene-linear 709). make(cx, cy, rot, scale, W, H, flip) -> (rgb, z, conf)."""
import numpy as np, cv2, os, tifffile
cv2.setNumThreads(1)
D = os.path.dirname(os.path.abspath(__file__)) + '/'


def matrix(cx, cy, deg, scale, W, H):
    """master px -> canvas px. deg = counter-clockwise turn as seen on screen."""
    t = np.deg2rad(deg); c, s = np.cos(t) * scale, np.sin(t) * scale
    A = np.array([[c, s], [-s, c]])
    b = np.array([W / 2, H / 2]) - A @ np.array([cx, cy])
    return np.hstack([A, b[:, None]])


def make(cx, cy, deg, scale, W, H):
    m = np.load(D + 'master.npy', mmap_mode='r')
    M = matrix(cx, cy, deg, scale, W, H)
    f = 2 if scale <= .5 else 1
    # only the needed source box
    Mi = cv2.invertAffineTransform(M)
    P = np.array([[0, 0], [W, 0], [0, H], [W, H]], float) @ Mi[:, :2].T + Mi[:, 2]
    x0, y0 = np.maximum(np.floor(P.min(0)) - 8, 0).astype(int) // 2 * 2
    x1, y1 = np.minimum(np.ceil(P.max(0)) + 8, [m.shape[1], m.shape[0]]).astype(int) // 2 * 2
    h, w = (y1 - y0) // f, (x1 - x0) // f
    src = np.empty((h, w, 3), np.float32)
    for y in range(0, h, 512):
        n = min(512, h - y)
        src[y:y + n] = cv2.resize(np.array(m[y0 + y * f:y0 + (y + n) * f, x0:x1]), (w, n), interpolation=cv2.INTER_AREA) if f > 1 else m[y0 + y:y0 + y + n, x0:x1]
    s2 = scale * f
    if s2 < .95:
        sg = .42 * np.sqrt(1 / s2 ** 2 - 1)
        src = cv2.GaussianBlur(src, (0, 0), sg)
    N = M.copy(); N[:, :2] *= f; N[:, 2] = M[:, :2] @ (np.array([x0, y0]) + (f - 1) / 2) + M[:, 2]
    out = cv2.warpAffine(src, N, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return (out, *depth(cx, cy, deg, scale, W, H))


def depth(cx, cy, deg, scale, W, H):
    M = matrix(cx, cy, deg, scale, W, H)
    d = tifffile.imread(D + 'depth.tif').astype(np.float32)
    K = M.copy(); K[:, :2] *= 16; K[:, 2] = M[:, :2] @ np.array([7.5, 7.5]) + M[:, 2]
    z, q = [cv2.warpAffine(p, K, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for p in d]
    return z, q


if __name__ == '__main__':
    o, z, q = make(4740, 3250, 91 - 2, 1 / 3, 2250, 3000)
    np.save(D + 'w_base.npy', o); np.save(D + 'w_z.npy', np.stack([z, q]))
