"""My own operations on top of hand.py."""
import numpy as np, cv2, hand
from hand import Win, Field, LUM, EPS, step
from PIL import Image

TURN = -88.4


def gamut(p, t=.6, lim=2.0, top=.985, pw=1.3):
    """Bring colours no screen can show smoothly inside: distance from grey over t is eased so that lim lands on top."""
    s = ((lim - t) ** -pw * (((lim - t) / (top - t)) ** pw - 1)) ** (-1 / pw)

    def eased(a, k):
        m = np.maximum(a.max(-1, keepdims=True), 1e-6)
        d = (m - a) / m
        e = np.maximum(d - t, 0)
        d = np.where(d > t, t + e / (1 + (e / s) ** pw) ** (1 / pw), d)
        return m * (1 - np.minimum(d, .995))
    return p.own(eased)


def flat(p, size):
    """Light in stops averaged over size px, over the animal only: the ground does not pull."""
    b = p.stack.body if hasattr(p, 'stack') else None
    L = p.lum.point(lambda a: np.maximum(a, -10.5))
    n, d = (L * b).blur(size), b.blur(size)
    return n.point(lambda a, q: a / np.maximum(q, 1e-3), d)


def baked(a, k0, name='baked'):
    """A Field from a whole-picture array sampled every k0 px."""
    a = a if a.ndim == 3 else a[..., None]

    def fn(w):
        k = max(k0, w.k)
        v = Win(w.x, w.y, w.w, w.h, w.k).pad(2 * k, k)
        q = k // k0
        y = np.clip(np.arange(v.y // k0, (v.y + v.h) // k0), 0, a.shape[0] - 1)
        x = np.clip(np.arange(v.x // k0, (v.x + v.w) // k0), 0, a.shape[1] - 1)
        b = np.asarray(a[y[0]:y[-1] + 1, x[0]:x[-1] + 1])[np.ix_(y - y[0], x - x[0])].astype(np.float32)
        if q > 1:
            b = b.reshape(b.shape[0] // q, q, b.shape[1] // q, q, -1).mean((1, 3))
        return hand._fit(b, v, w)
    return Field(fn, name)


def board(pics, out, long_side=1300, cols=3, **kw):
    """Plates head-up beside each other, to choose between."""
    ims = []
    for n, p in pics:
        p.plate('_t.png', long_side=long_side, turn=TURN, **kw)
        ims.append((n, Image.open('_t.png').convert('RGB')))
    w, h = max(i.width for _, i in ims), max(i.height for _, i in ims)
    r = -(-len(ims) // cols)
    S = Image.new('RGB', (cols * (w + 8), r * (h + 8)), (60, 60, 60))
    d = hand.ImageDraw.Draw(S)
    for j, (n, i) in enumerate(ims):
        S.paste(i, ((j % cols) * (w + 8), (j // cols) * (h + 8)))
        d.text(((j % cols) * (w + 8) + 6, (j // cols) * (h + 8) + 4), n, (255, 255, 255), hand._font(16))
    S.save(out)
    print(out, S.size)


def azure(p, turn=-14):
    """Blue eased into the screen's range drifts to violet; bring it back to the blue one sees in the raw light."""
    return p.colour(1., turn, mask=p.hue(275, 32))


def bake(p, k0=2, name='baked', T=1024, box=None):
    """Work the picture (or a box of it) out once at one sample every k0 px and go on from that."""
    X, Y, W, H = box or (0, 0) + p.stack.size
    X, Y, W, H = X // 64 * 64, Y // 64 * 64, -(-W // 64) * 64, -(-H // 64) * 64
    out = np.zeros((-(-(Y + H) // k0), -(-(X + W) // k0), 3), np.float16)       # outside the box: never touched, never paid
    for y in range(Y, Y + H, T):
        for x in range(X, X + W, T):
            w = Win(x, y, min(T, X + W - x), min(T, Y + H - y), k0)
            out[y // k0:(y + w.h) // k0, x // k0:(x + w.w) // k0] = p.rgb.at(w)[:, :, :3]
    hand._cache.clear(); hand._order.clear(); hand._size[0] = 0
    return p._new(baked(out, k0, name), name)


def one_gold(p, mask, low=80., high=96., pull=.65, sat=1.12, width=40.):
    """Gather the yellows and peaches round one gold: hue differences there shrink, the light stays."""
    def fn(a, m):
        y = np.maximum(a @ LUM, 1e-9)[..., None]
        b = hand.oklab(np.maximum(a, 0))
        c, h = np.hypot(b[..., 1], b[..., 2]), np.degrees(np.arctan2(b[..., 2], b[..., 1]))
        to = low + (high - low) * step(np.log2(y[..., 0]), -6., 0.)            # deep gold is orange, bright gold is yellow
        d = (h - to + 180) % 360 - 180
        t = (1 - step(np.abs(d), width * .7, width * 1.3)) * m[..., 0] * step(c / np.maximum(b[..., 0], 1e-6), .03, .08)
        n = np.radians(to + d * (1 - pull * t))
        c = c * (1 + (sat - 1) * t)
        b[..., 1], b[..., 2] = c * np.cos(n), c * np.sin(n)
        o = np.maximum(hand.unoklab(b), 0)
        return o * (y / np.maximum((o @ LUM)[..., None], 1e-9)).clip(.2, 5)
    return p._new(p.rgb.point(fn, mask), 'one gold')


def where(px, py, size, box, turn=TURN, margin=0.):
    """The master place shown at px, py of a plate of the given size (w, h)."""
    x, y, w, h = box
    c, q = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    W, H = abs(w * c) + abs(h * q), abs(w * q) + abs(h * c)
    m = margin * max(W, H)
    z = max(size) / (max(W, H) + 2 * m)
    u, v = px / z - (W + 2 * m) / 2, py / z - (H + 2 * m) / 2
    return round(x + w / 2 + u * c + v * q), round(y + h / 2 - u * q + v * c)
