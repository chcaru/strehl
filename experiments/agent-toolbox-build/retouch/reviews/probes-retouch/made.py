"""Made animals of the reviewer, other than the author's: a trunk and limbs, each with a colour and a skin of its own, so that every px tells whose it is. Import this first: it sets the paths."""
import os
import pathlib
import sys

import cv2
import numpy as np
import tifffile

ROOT = pathlib.Path(os.environ.get('REVIEW_TREE') or pathlib.Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'scripts'))
import bench                                            # noqa: E402

J, RT = sys.modules['bench.joints'], sys.modules['bench.retouch']
OUT = pathlib.Path(os.environ['REVIEW_OUT']) / 'out'


def retouch(*what, **how):
    """The call, and every made edge that stops it accepted by name: `.stopped` tells how many there were. From 0c7489e25 on the call writes nothing until that is done."""
    call = bench.retouch
    try:
        r = call(*what, **how)
        r.stopped = 0
    except getattr(call, 'MadeEdge', ()) as no:
        r = call(*what, accept=[(e.x, e.y) for e in no.made], **how)
        r.stopped = len(no.made)
    return r


for _f in ('twin', 'other', 'given', 'flipped', 'MadeEdge'):
    if hasattr(bench.retouch, _f):
        setattr(retouch, _f, getattr(bench.retouch, _f))
H, W = 640, 820
A = np.array([(330., 300.), (215., 250.), (120., 330.), (85., 450.)])          # a limb of three bones
B = np.array([(335., 420.), (215., 345.), (70., 250.)])                         # one that crosses it
TRUNK = (450., 340., 140., 190.)                                                # middle and half axes
COLOUR = dict(trunk=(70, 120, 60), a=(150, 90, 60), b=(60, 80, 150))
_n = [0]


def skin(seed, colour, h=H, w=W, fine=1.1, deep=14):
    g = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32), (0, 0), fine)
    return np.float32(colour)[None, None] + deep * (g / g.std())[..., None]


def limb(p, half, h=H, w=W):
    """How much of each px a limb covers: 0 to 1, with an edge 1 px wide."""
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    out = np.zeros((h, w), np.float32)
    for a, b in zip(p[:-1], p[1:]):
        d = b - a
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1)
        out = np.maximum(out, np.clip(half + .5 - np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]), 0, 1))
    return out


def oval(at=TRUNK, h=H, w=W):
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y, a, b = at
    return np.clip((1 - np.hypot((X - x) / a, (Y - y) / b)) * min(a, b) + .5, 0, 1)


def picture(order=('trunk', 'a', 'b'), glow=0, ground=0, colours=COLOUR, half=14):
    """Codes of 16 bits, and the true cover of each part. `order`: the later on top. `glow`: steps of 255 of dim light round the animal, falling off over some 8 px."""
    what = dict(trunk=oval(), a=limb(A, half), b=limb(B, half))
    v = np.full((H, W, 3), float(ground), np.float32)
    if glow:
        every = np.max([what[n] for n in order], 0)
        v += glow * np.exp(-cv2.distanceTransform(np.uint8(every < .5), cv2.DIST_L2, 5) / 6)[..., None]
    for n in order:
        v = v * (1 - what[n][..., None]) + skin(11 + sum(map(ord, n)), colours[n]) * what[n][..., None]
    return bits(v), what


def bits(v, to=np.uint16):
    return to(np.clip(v, 0, 255) * (257 if to is np.uint16 else 1) + .5)


def new(end='.tiff'):
    _n[0] += 1
    return OUT / f'{os.getpid()}-{_n[0]}{end}'


def save(a, end='.tiff'):
    f = new(end)
    if end == '.png':
        cv2.imencode('.png', a[..., ::-1] if a.ndim == 3 and a.shape[2] == 3 else a)[1].tofile(f)
    else:
        tifffile.imwrite(f, a, photometric='rgb' if a.ndim == 3 else 'minisblack')
    return f


def read(r):
    """The px of a file as `retouch` itself holds them: its layers in the order of the file as its own reader gives them."""
    f = pathlib.Path(getattr(r, 'file', r))
    return np.array(RT.Covering._read(f, f.suffix != '.png'))


def round_(p, wide):
    """A polygon round a limb."""
    p = np.asarray(p, float)
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.hypot(*d.T)[:, None] * wide
    q = p.copy()
    q[-1] += (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2])) * wide
    return [tuple(v) for v in np.concatenate([q + n, (q - n)[::-1]])]


def egg(at=TRUNK, more=0):
    t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    return [(at[0] + (at[2] + more) * np.cos(v), at[1] + (at[3] + more) * np.sin(v)) for v in t]


def turned(p, *degrees):
    p = np.asarray(p, float)
    a = J._angles(p) + np.radians(degrees)
    return np.concatenate([p[:1], p[0] + np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * J.lengths(p)[:, None], 0)])


def crop(a, x, y, half=70, times=3):
    """A native crop, each px a square of `times`, black beyond the picture."""
    v = np.uint8(a[..., :3] // 257) if a.dtype == np.uint16 else np.uint8(a[..., :3])
    v = np.pad(v, ((half, half), (half, half), (0, 0)))[int(y):int(y) + 2 * half, int(x):int(x) + 2 * half]
    return v.repeat(times, 0).repeat(times, 1)


def sheet(name, *rows):
    cv2.imencode('.png', np.concatenate([np.concatenate(r, 1) for r in rows])[..., ::-1])[1].tofile(OUT.parent / f'{name}.png')


def say(name, do):
    """What a call answers, or its refusal."""
    try:
        got = do()
    except Exception as why:                            # noqa: BLE001: the kind of the refusal is what is asked
        print(f'{name}: REFUSED, {type(why).__name__}: {str(why)[:230]}', flush=True)
        return None
    print(f'{name}: TAKEN' + (f', after {got.stopped} made edges were accepted by name' if getattr(got, 'stopped', 0) else ''), flush=True)
    return got


def told(r):
    return '\n'.join('      ' + line[:260] for line in repr(r).splitlines() if not line.startswith('the record'))
