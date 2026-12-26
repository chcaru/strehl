"""The few parts of torch that make.py uses, in NumPy and OpenCV: for a computer without torch. Same pictures, slower."""

import types
import numpy as np, cv2

half = float32 = np.float32
long = np.int64
bool_ = np.bool_


class A(np.ndarray):
    def clamp(s, min=None, max=None):
        return np.clip(s, min, max)

    def to(s, t):
        return s.astype(t) if t in (np.float32, np.int64) else s

    def float(s):
        return s.astype(np.float32)

    def long(s):
        return s.astype(np.int64)

    def cpu(s):
        return s

    def numpy(s):
        return np.asarray(s)

    def permute(s, *a):
        return s.transpose(a)

    def norm(s, dim=None):
        return np.sqrt((s * s).sum(dim))

    def amax(s, dim, keepdim=False):
        return s.max(axis=dim, keepdims=keepdim)

    def abs(s):
        return np.abs(s)

    def sqrt(s):
        return np.sqrt(s)

    def frac(s):
        return s - np.trunc(s)

    def expand(s, *a):
        return np.broadcast_to(s, a).view(A)

    def clone(s):
        return s.copy()

    def mean(s, axis=None, keepdim=False, **k):
        return np.ndarray.mean(s, axis, keepdims=k.pop("keepdims", keepdim), **k)


f = lambda a: np.asarray(a, np.float32 if np.asarray(a).dtype == np.float64 else None).view(A)


def tensor(a, device=None, dtype=None):
    return np.array(a, dtype or (np.float32 if np.asarray(a).dtype.kind == "f" else None)).view(A)


def from_numpy(a):
    return f(a)


def zeros(shape, dtype=np.float32, device=None):
    return np.zeros(shape, dtype).view(A)


def full_like(a, v):
    return np.full(a.shape, v, a.dtype).view(A)


def zeros_like(a, dtype=None):
    return np.zeros(a.shape, dtype or a.dtype).view(A)


def ones_like(a, dtype=None):
    return np.ones(a.shape, dtype or a.dtype).view(A)


def arange(*a, device=None):
    return np.arange(*a).astype(np.float32).view(A)


def eye(n, device=None):
    return np.eye(n, dtype=np.float32).view(A)


def meshgrid(*a, indexing="ij"):
    return [x.view(A) for x in np.meshgrid(*a, indexing=indexing)]


def stack(l, dim=0):
    return np.stack(l, dim).view(A)


def cat(l, dim=0):
    return np.concatenate(l, dim).view(A)


def nonzero(a):
    return np.argwhere(a).view(A)


def where(c, a, b):
    return f(np.where(c, a, b))


def rand(shape, device=None, generator=None):
    return generator.random(shape, dtype=np.float32).view(A)


def Generator(device=None):
    return types.SimpleNamespace(manual_seed=lambda s: np.random.default_rng(s))


def set_grad_enabled(_):
    pass


sin, exp, floor, minimum, remainder, log2 = np.sin, np.exp, np.floor, np.minimum, np.remainder, np.log2


def acos(a):
    return np.arccos(a)


cuda = types.SimpleNamespace(is_available=lambda: False, empty_cache=lambda: None)


def grid_sample(t, g, mode="bilinear", align_corners=False):
    """Read t (1, c, h, w) at g (1, 1, n, 2), -1 to 1; outside is 0."""
    _, c, h, w = t.shape
    n = g.shape[2]
    k = max(1, min(1024, n))
    m = -(-n // k)
    G = np.full((m * k, 2), -9, np.float32)
    G[:n] = g[0, 0]
    u = ((G[:, 0] + 1) * w / 2 - 0.5).reshape(m, k)
    v = ((G[:, 1] + 1) * h / 2 - 0.5).reshape(m, k)
    o = [
        cv2.remap(np.asarray(t[0, i]), u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).reshape(
            -1
        )[:n]
        for i in range(c)
    ]
    return np.stack(o)[None, :, None].view(A)


def avg_pool2d(t, k, stride=None, padding=0):
    if stride == 1:
        return np.stack([cv2.blur(np.asarray(x), (k, k)) for x in t[0]])[None].view(A)
    b, c, h, w = t.shape
    h, w = h // k, w // k
    return np.stack(
        [
            cv2.resize(np.asarray(x[: h * k, : w * k]), (w, h), interpolation=cv2.INTER_AREA)
            for x in t[0]
        ]
    )[None].view(A)


def interpolate(t, size, mode="area"):
    return np.stack(
        [
            cv2.resize(
                np.asarray(x, np.float32),
                (size[1], size[0]),
                interpolation=cv2.INTER_AREA if mode == "area" else cv2.INTER_LINEAR,
            )
            for x in t[0]
        ]
    )[None].view(A)


def conv2d(t, k, padding=0):
    return cv2.filter2D(np.asarray(t[0, 0]), -1, np.asarray(k[0, 0]), borderType=cv2.BORDER_CONSTANT)[
        None, None
    ].view(A)


functional = types.SimpleNamespace(
    grid_sample=grid_sample, avg_pool2d=avg_pool2d, interpolate=interpolate, conv2d=conv2d
)
