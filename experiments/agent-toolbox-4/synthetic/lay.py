"""lay a part of an animal onto another place by landmarks. Plain arrays: numpy, OpenCV, SciPy. Light is linear (gamma 2.2 taken off)."""
import numpy as np, cv2
cv2.setNumThreads(4)
G = 2.2
_a = None
def pic():
    global _a
    if _a is None: _a = np.load(r'G:/strehl-work/tb4-synth/c.npy', mmap_mode='r')
    return _a
def cut(box):                                   # x0,y0,x1,y1 -> linear light
    x0, y0, x1, y1 = box
    return (pic()[y0:y1, x0:x1].astype(np.float32) / 65535.) ** G
def shown(l): return np.clip(l, 0, 1) ** (1 / G)
def save(name, l): cv2.imwrite(name, (shown(l)[..., ::-1] * 255 + .5).astype('u1'))
def bones(points, step=15):                     # points along a chain of joints; same count on both sides
    def f(P, ref):
        out = []
        for i in range(len(P) - 1):
            n = max(2, int(np.linalg.norm(ref[i + 1] - ref[i]) / step))
            out += [P[i] + (P[i + 1] - P[i]) * k / n for k in range(n)]
        return np.array(out + [P[-1]])
    return f
def similarity(q, p, mirror, w=None):
    """least squares q -> p with turn, scale, shift, and a mirror if asked. 2x3"""
    w = np.ones(len(q)) if w is None else w
    zq, zp = q[:, 0] + 1j * q[:, 1], p[:, 0] + 1j * p[:, 1]
    if mirror: zq = np.conj(zq)
    mq, mp = (w * zq).sum() / w.sum(), (w * zp).sum() / w.sum()
    s = (w * (zp - mp) * np.conj(zq - mq)).sum() / (w * abs(zq - mq) ** 2).sum()
    t = mp - s * mq
    k = -1 if mirror else 1
    return np.array([[s.real, -k * s.imag, t.real], [s.imag, k * s.real, t.imag]]), abs(s), np.degrees(np.angle(s))
def bend_map(box, q, p, mirror, power=2.0, grid=8):
    """moving least squares, similarity form: a separate turn and scale at each place, led by the nearest bone."""
    x0, y0, x1, y1 = box
    gx, gy = np.meshgrid(np.arange(x0, x1 + grid, grid, float), np.arange(y0, y1 + grid, grid, float))
    v = gx + 1j * gy
    zq, zp = q[:, 0] + 1j * q[:, 1], p[:, 0] + 1j * p[:, 1]
    if mirror: zq, v = np.conj(zq), np.conj(v)
    w = 1 / (abs(v[..., None] - zq) ** 2 + 30.) ** power
    W = w.sum(-1); mq = (w * zq).sum(-1) / W; mp = (w * zp).sum(-1) / W
    dq = zq - mq[..., None]
    s = (w * (zp - mp[..., None]) * np.conj(dq)).sum(-1) / (w * abs(dq) ** 2).sum(-1)
    o = s * (v - mq) + mp
    H, Wd = y1 - y0, x1 - x0
    M = np.array([[1 / grid, 0, 0], [0, 1 / grid, 0]], float)
    up = lambda a: cv2.warpAffine(a.astype(np.float32), M, (Wd, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    return up(o.real), up(o.imag), abs(s)
def plain_map(box, A):
    x0, y0, x1, y1 = box
    X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    return (A[0, 0] * X + A[0, 1] * Y + A[0, 2]).astype(np.float32), (A[1, 0] * X + A[1, 1] * Y + A[1, 2]).astype(np.float32)
def fetch(src, sbox, mx, my, how=cv2.INTER_LANCZOS4):
    return np.maximum(cv2.remap(src, mx - float(sbox[0]), my - float(sbox[1]), how, borderMode=cv2.BORDER_CONSTANT), 0)
def poly(box, pts, soft=1.5):
    x0, y0, x1, y1 = box
    m = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.fillPoly(m, [np.round((np.array(pts, float) - (x0, y0)) * 16).astype(np.int32)], 1., cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), soft) if soft else m
lum = lambda l: l @ np.array([.2126, .7152, .0722], np.float32)
def body(l, t=.0006):                           # the animal on an exactly black ground, small holes closed
    m = (lum(l) > t).astype('u1')
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), 'u1')) > 0
def grain(l, m):                                # finest grain where the skin is dark and smooth, in shown lightness
    s = shown(lum(l)); h = s - cv2.GaussianBlur(s, (0, 0), 1.2)
    k = m & (cv2.GaussianBlur(s, (0, 0), 6) < .22) & (cv2.erode(m.astype('u1'), np.ones((15, 15), 'u1')) > 0)
    return 1.4826 * np.median(abs(h[k] - np.median(h[k]))) if k.sum() > 500 else np.nan
def lab(l): return cv2.cvtColor(shown(l).astype(np.float32), cv2.COLOR_RGB2LAB)
def score(t, d, within=None):
    """truth, drawn. likeness of outline and of light at four blurs, inside the union of both outlines"""
    a, b = body(t), body(d)
    if within is not None: a, b = a & within, b & within
    u = a | b
    r = {'outline shared': (a & b).sum() / max(u.sum(), 1)}
    for s in (0, 4, 16, 48):
        x, y = shown(lum(t)), shown(lum(d))
        if s: x, y = cv2.GaussianBlur(x, (0, 0), s), cv2.GaussianBlur(y, (0, 0), s)
        r['light r, blur %d' % s] = np.corrcoef(x[u], y[u])[0, 1] if y[u].std() > 0 else 0.
    A, B = lab(t), lab(d)
    r['median L*'] = (np.median(A[..., 0][a]), np.median(B[..., 0][b]) if b.any() else 0)
    r['mean dE there'] = float(np.linalg.norm(A - B, axis=-1)[u].mean())
    r['grain x1000'] = (1000 * grain(t, a), 1000 * grain(d, b) if b.any() else 0)
    return r
def show(name, r): print('%-34s' % name, ' '.join('%s %s' % (k, ('%.2f' % v) if np.isscalar(v) else '%.1f>%.1f' % v) for k, v in r.items()), flush=True)
