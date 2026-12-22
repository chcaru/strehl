"""qf-unionnoise: the average of the passes' finished linear masters, plain and with the passes laid on each other.

    python -B average.py masters <out dir> <report.json> <nits.json> <p1 tag> <p2 tag> <p3 tag>
    python -B average.py control <lum.npy>

Work root C:/strehl-scratch/impl/qf-unionnoise; a tag is a folder of runs/ with a master.tiff on the common grid.

1. Light: every pass is brought to the first one's by one gain (noise.gain: the median ratio of block medians on the brighter blocks).
2. Laying on: the shift of a pass against the first, from the luminance between 1.5 and 6 px, least squares in tiles of 128 px whose
   sums are smoothed over neighbours first (so a tile without texture takes what its neighbours say), three rounds. The field is
   made smooth and all three channels are drawn through it once with an eight-tap Lanczos kernel.
3. The mean of the three. No choice between passes anywhere.
Written: <out dir>/avg0 (step 1 and 3 only) and <out dir>/avgr (all), each a copy of the first pass's master with new pixels, so the
header, its profile and its display baseline are the first pass's.

Detail in the report: in each band the variance of a picture less its noise, over the same of pass 1. Noise of one pass: half
the variance of the difference of two passes laid on each other; of a mean of three, a third of that.
`control`: the picture against itself displaced by a known smooth field and by none."""
import json
import pathlib
import shutil
import sys

import cv2
import numpy as np
import tifffile

sys.dont_write_bytecode = True
import noise

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-unionnoise')
LUM = np.array([.2126, .7152, .0722], np.float32)
T = 128
BANDS = noise.FINE


def sums(a, b):
    s = noise.blur((a + b) / 2, .7)
    gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0, ksize=3, scale=1 / 8), cv2.Sobel(s, cv2.CV_32F, 0, 1, ksize=3, scale=1 / 8)
    d, X, Y = (noise.blur(v, 1.5) - noise.blur(v, 6) for v in (b - a, gx, gy))
    w = 1 / np.maximum(noise.blur(s, 8), 1e-4) ** 2
    H, W = (n // T * T for n in a.shape)
    return [(w * p * q)[:H, :W].reshape(H // T, T, W // T, T).sum((1, 3), dtype=np.float64) for p, q in ((X, X), (X, Y), (Y, Y), (X, d), (Y, d))]


def solve(q):
    near, wide = ([cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE) for v in q] for s in (.8, 6.))
    # The wide answer counts for a twentieth of the typical tile: it decides only where the near one has nothing to say.
    e = .05 * np.median(near[0] + near[2]) / np.maximum(wide[0] + wide[2], 1e-30)
    A, B, C, U, V = (n + e * w for n, w in zip(near, wide))
    D = np.maximum(A * C - B * B, 1e-30)
    return np.clip((C * U - B * V) / D, -2, 2), np.clip((A * V - B * U) / D, -2, 2)


def field(t, shape):
    """Tile values to every pixel, tile centres at (i + 1/2) T."""
    y, x = np.mgrid[:shape[0], :shape[1]].astype(np.float32)
    return cv2.remap(t.astype(np.float32), (x + .5) / T - .5, (y + .5) / T - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def draw(b, dx, dy):
    y, x = np.mgrid[:b.shape[0], :b.shape[1]].astype(np.float32)
    x -= dx
    y -= dy
    return cv2.remap(b, x, y, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


def lay(a, b, rounds=3):
    """The smooth field (dx, dy) that lays b on a, and what is left at the end, px per tile."""
    X, Y = np.zeros(a.shape, np.float32), np.zeros(a.shape, np.float32)
    out = b
    for r in range(rounds + 1):
        q = sums(a, out)
        dx, dy = solve(q)
        if r == rounds:
            return X, Y, np.hypot(dx, dy), q[0] + q[2]
        X, Y = X + field(dx, a.shape), Y + field(dy, a.shape)
        out = draw(b, X, Y)


def masters(out, report, nits, tags):
    out = pathlib.Path(out)
    rgb = [np.array(tifffile.memmap(ROOT / 'runs' / t / 'master.tiff', mode='r')[..., :3], np.float32) for t in tags]
    y = [v @ LUM for v in rgb]
    g = [1.] + [noise.gain(y[0], v) for v in y[1:]]
    rep = {'gain to the first': g}
    for i in (1, 2):
        rgb[i] *= g[i]
        y[i] = y[i] * g[i]
    m = noise.med(y[0])
    cl = noise.classes(m, json.load(open(nits)))
    ok = noise.inside(y[0].shape) & (m > 0)
    animal = {'0.4 to 3 nits': (cl['0.4 to 1 nits'] | cl['1 to 3 nits']) & ok, '3 to 30 nits': (cl['3 to 10 nits'] | cl['10 to 30 nits']) & ok}

    def write(name, v):
        d = out / name
        d.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'runs' / tags[0] / 'master.tiff', d / 'master.tiff')
        t = tifffile.memmap(d / 'master.tiff', mode='r+')
        t[..., :3] = v
        t.flush()
        np.save(ROOT / 'lum' / (name + '.npy'), v @ LUM)
        return v @ LUM
    y0 = write('avg0', (rgb[0] + rgb[1] + rgb[2]) / 3)
    for i in (1, 2):
        X, Y, left, conf = lay(y[0], y[i])
        k = noise.inside((left.shape[0] * 32, left.shape[1] * 32))
        L = np.hypot(X, Y)[64::128, 64::128][:left.shape[0], :left.shape[1]]
        q = conf > np.median(conf)
        rep['pass %d' % (i + 1)] = {'shift, px, median and 90th of textured tiles': np.percentile(L[q], (50, 90)).round(3).tolist(),
                                    'left at the end, px': np.percentile(left[q], (50, 90)).round(3).tolist()}
        rgb[i] = np.dstack([draw(rgb[i][..., c], X, Y) for c in range(3)])
        y[i] = rgb[i] @ LUM
        np.savez_compressed(out / ('field-%d.npz' % (i + 1)), dx=X[64::128, 64::128], dy=Y[64::128, 64::128], conf=conf)
    yr = write('avgr', (rgb[0] + rgb[1] + rgb[2]) / 3)
    m = noise.level(m, cl, ok)
    for bn, lo, hi in BANDS + (('4 to 8 px', 4, 8),):
        def part(v):
            return noise.blur(v, lo) - noise.blur(v, hi)
        A, B, M0, MR = (part(v) for v in (y[0], y[1], y0, yr))
        t, va, v0, vr = noise.cov(A - B, A - B) / 2, noise.cov(A, A), noise.cov(M0, M0), noise.cov(MR, MR)
        flat = noise.rsd(part(y[2])) / np.maximum(m, 1e-9)
        for cn, k in animal.items():
            for gn, gr in noise.groups(k, flat).items():
                f = lambda v: float((v[gr] / m[gr] ** 2).mean())
                s = f(va) - f(t)
                rep.setdefault(bn, {}).setdefault(cn, {})[gn] = {
                    'noise of one pass, % of light': round(100 * f(t) ** .5, 2), 'detail of pass 1, % of light': round(100 * max(s, 0) ** .5, 2),
                    'detail, plain mean over pass 1': round((max(f(v0) - f(t) / 3, 0) / s) ** .5, 3) if s > 0 else None,
                    'detail, laid mean over pass 1': round((max(f(vr) - f(t) / 3, 0) / s) ** .5, 3) if s > 0 else None,
                    'robust: pass 1, plain mean, laid mean': [round(100 * float(np.median(noise.rsd(v)[gr] / m[gr])), 2) for v in (A, M0, MR)]}
    json.dump(rep, open(report, 'w', newline='\n'), indent=1)
    print(json.dumps(rep, indent=1))


def control(f):
    a = np.load(f)[1024:4096, 2048:6144]
    y, x = np.mgrid[:a.shape[0], :a.shape[1]].astype(np.float32)
    want = (.5 + .3 * np.sin(x / 900), -.4 + .3 * np.cos(y / 700))
    for name, (u, v) in (('no shift', (0 * x, 0 * x)), ('a smooth shift of 0.2 to 0.9 px', want)):
        # b(x) = a(x + shift)
        b = cv2.remap(a, x + u, y + v, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        rng = np.random.default_rng(1)
        n = lambda: .05 * noise.blur(a, 4) * noise.blur(rng.standard_normal(a.shape).astype(np.float32), .6) / .45
        X, Y, left, conf = lay(a + n(), b + n())
        e = np.hypot(X - u, Y - v)[200:-200, 200:-200]
        print('%s: planted median %.3f px, read %.3f; error median %.3f, 90th %.3f px' % (
            name, np.median(np.hypot(u, v)), np.median(np.hypot(X, Y)), np.median(e), np.percentile(e, 90)))


if __name__ == '__main__':
    cv2.setNumThreads(6)
    control(sys.argv[2]) if sys.argv[1] == 'control' else masters(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
