"""The law of a groove: it shines where it runs square to the line midway between the lamp and the eye. Units are millimetres. The
sheet is z = 0, x to the right, y up, the eye at z > 0; a point that is to be seen lies behind the sheet at z = -depth."""
import numpy as np

AWAY = 600.                                                        # the eye from the sheet
LAMP = np.array([0., 849., 849.])                                  # 45 degrees up, 1.2 m off
SWING = np.radians(np.arange(-18, 18.01, .5))                      # the eye's walk from side to side


def eye(a):
    return np.array([AWAY * np.sin(a), 0, AWAY * np.cos(a)])


def _midway(x, y, E, L):
    def towards(Q):
        dx, dy = Q[0] - x, Q[1] - y
        n = np.sqrt(dx * dx + dy * dy + Q[2] ** 2)
        return dx / n, dy / n
    a, b = towards(E), towards(L)
    return a[0] + b[0], a[1] + b[1]


def grooves(P, L=LAMP):
    """One line of points for each (x, y, depth) of P. x is exact for every place of the eye; y follows from the law."""
    X, Y, d = P.T
    m = len(SWING) // 2
    G = np.zeros((len(P), len(SWING), 2))
    for k, a in enumerate(SWING):
        E = eye(a)
        G[:, k, 0] = X + (E[0] - X) * d / (d + E[2])
    G[:, m, 1] = Y - Y * d / (d + AWAY)
    for step in (1, -1):
        y, k = G[:, m, 1].copy(), m
        while 0 <= k + step < len(SWING):
            x = G[:, k, 0]
            dx = G[:, k + step, 0] - x
            hx, hy = _midway(x, y, eye(SWING[k]), L)
            s1 = -hx / hy
            hx, hy = _midway(x + dx, y + s1 * dx, eye(SWING[k + step]), L)
            y = y + dx * (s1 - hx / hy) / 2
            k += step
            G[:, k, 1] = y
    return G


def glints(G, E, L=LAMP):
    """Where each groove shines for an eye at E. It knows the lines alone, and not how they were made."""
    a, b = G[:, :-1], G[:, 1:]
    t, mid = b - a, (a + b) / 2
    hx, hy = _midway(mid[..., 0], mid[..., 1], E, L)
    f = (t[..., 0] * hx + t[..., 1] * hy) / np.hypot(t[..., 0], t[..., 1])
    turns = np.sign(f[:, :-1]) * np.sign(f[:, 1:]) <= 0
    i, ok, r = turns.argmax(1), turns.any(1), np.arange(len(G))
    f0, f1 = f[r, i], f[r, i + 1]
    w = (f0 / np.where(f0 == f1, 1, f0 - f1))[:, None]
    return mid[r, i] * (1 - w) + mid[r, i + 1] * w, ok


def seen(G, a=0., L=LAMP, apart=64.):
    """(the points in space that two eyes see, for which grooves both eyes see one): the test of a sheet that is only computed."""
    side = np.array([np.cos(a), 0, -np.sin(a)]) * apart / 2
    El, Er = eye(a) - side, eye(a) + side
    (l, o1), (r, o2) = glints(G, El, L), glints(G, Er, L)
    u, v = np.c_[l, 0 * l[:, :1]] - El, np.c_[r, 0 * r[:, :1]] - Er
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    w = El - Er
    uv, uw, vw = (u * v).sum(1), (u * w).sum(1), (v * w).sum(1)
    s, t = (uv * vw - uw) / (1 - uv ** 2), (vw - uv * uw) / (1 - uv ** 2)
    return (El + u * s[:, None] + Er + v * t[:, None]) / 2, o1 & o2
