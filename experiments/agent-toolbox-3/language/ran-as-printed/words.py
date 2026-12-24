"""A few words the three texts share. Each is a gather written out with `at`: a mean, or a greatest or least
value, over a plain list of moves. Nothing here is new to the evaluator."""
import math
from look import *

def places_at(f, dx, dy): return at(f, float(dx), float(dy), max(abs(dx), abs(dy), 1)) if dx or dy else f

def along(f, weights):
    """A mean over moves along x, then along y."""
    r = len(weights) // 2
    for axis in (0, 1):
        o = None
        for i, k in enumerate(weights):
            v = places_at(f, *((i - r, 0) if axis == 0 else (0, i - r))) * float(k)
            o = v if o is None else o + v
        f = o
    return f

def bell(f, sigma, radius=None):
    """Gaussian mean; the default radius is that of cv2.GaussianBlur on floating values."""
    r = radius or (int(round(sigma * 8 + 1)) | 1) // 2
    k = [math.exp(-.5 * (i / sigma) ** 2) for i in range(-r, r + 1)]
    return along(f, [v / sum(k) for v in k])

def square(f, r): return along(f, [1 / (2 * r + 1)] * (2 * r + 1))
def least_of(f, moves):
    o = None
    for m in moves: o = places_at(f, *m) if o is None else low(o, places_at(f, *m))
    return o
def most_of(f, moves): return -least_of(-f, moves)
CROSS = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
def coded(v): return where(v <= 0.0031308, v * 12.92, 1.055 * high(v, 1e-9) ** (1 / 2.4) - 0.055)
def given(w, name): return w.field(f'{w.name}.{name}', w.g.zoom)      # a field that came in through a door
