"""Period-2 alternation (zipper/checker) in an export, after the site-lift spec's estimator: the demodulated second
difference (-1)^x * ([-1/4, 1/2, -1/4] along x) v, likewise along y and on the diagonal (-1)^(x+y) with the 3x3
[-1/8 ... 1/2] stencil, averaged over 32 px blocks of the subject (Y over 2 nits) and divided by the block's mean.
A straight ramp or exponential reads 0; a real thin line or glint reads high (decide with crops).
python -I period2.py <a.avif|master.tiff>... ; --control plants 1 % alternations."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from crop import read_region  # noqa: E402
from atlas import Y2020, REF_NITS  # noqa: E402

B = 32


def blocks(v):
    h, w = v.shape[0] // B * B, v.shape[1] // B * B
    return v[:h, :w].reshape(h // B, B, w // B, B).mean(axis=(1, 3))


def measure(lin):
    g = lin[..., 1].astype(np.float32)
    y = lin @ Y2020
    sx = np.where(np.arange(g.shape[1]) % 2 == 0, 1.0, -1.0).astype(np.float32)[None, :]
    sy = np.where(np.arange(g.shape[0]) % 2 == 0, 1.0, -1.0).astype(np.float32)[:, None]
    kx = np.array([[-0.25, 0.5, -0.25]], np.float32)
    kd = np.array([[-1, 2, -1], [2, -4, 2], [-1, 2, -1]], np.float32) / 16.0
    ax = blocks(sx * ndi.correlate(g, kx))
    ay = blocks(sy * ndi.correlate(g, kx.T))
    ad = blocks(sx * sy * ndi.correlate(g, kd))
    lvl = blocks(g)
    subj = blocks((y * REF_NITS > 2.0).astype(np.float32)) > 0.95
    out = {}
    for k, a in (('x', ax), ('y', ay), ('diag', ad)):
        r = np.abs(a[subj]) / np.maximum(lvl[subj], 1e-6)
        out[k] = (np.median(r), np.percentile(r, 99), (r > 0.01).mean()) if r.size else (np.nan,) * 3
    return out, int(subj.sum())


def show(name, res):
    out, n = res
    print('%-45s blocks %d | ' % (name, n) + ' | '.join(
        '%s median %.4f p99 %.4f share>1%% %.3f' % (k, *v) for k, v in out.items()), flush=True)


if __name__ != '__main__':
    pass
elif sys.argv[1] == '--control':
    rng = np.random.default_rng(3)
    yy, xx = np.indices((512, 512))
    base = (0.5 + 0.3 * np.exp(-xx / 200.0) + 0.01 * rng.standard_normal((512, 512))).astype(np.float32)
    lin = np.repeat(base[..., None], 3, axis=2)
    show('ramp + noise', measure(lin))
    z = lin.copy()
    z[..., 1] *= (1 + 0.01 * np.where(xx % 2 == 0, 1, -1))
    show('+1 % column alternation', measure(z))
    c = lin.copy()
    c[..., 1] *= (1 + 0.01 * np.where((xx + yy) % 2 == 0, 1, -1))
    show('+1 % checker', measure(c))
    sys.exit()
for p in (sys.argv[1:] if __name__ == '__main__' else []):
    import imagecodecs  # noqa: F401
    if p.lower().endswith('.avif'):
        a = imagecodecs.avif_decode(pathlib.Path(p).read_bytes())
        H, W = a.shape[:2]
        del a
    else:
        import tifffile
        H, W = tifffile.memmap(p).shape[:2]
    kind, lin = read_region(p, 0, 0, W, H)
    show(pathlib.Path(p).name, measure(lin))
