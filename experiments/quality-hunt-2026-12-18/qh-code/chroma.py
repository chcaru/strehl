"""qh-code-02: the carry's 1 px colour-difference smoothing, mirrored, and a guided prototype.

    python -I chroma.py synthetic
    python -I chroma.py pair <default master crop .npy> <raw-arm master crop .npy> <out prefix>

`smooth_chroma` mirrors crates/strehl-cli/src/merge_cmd/colour-carry.rs (red and blue replaced by
green plus their difference from green blurred by axial_colour::blur: separable Gaussian, sigma 1,
radius ceil(3 sigma) = 3, f32 taps normalised to sum 1, edge clamped). The Rust test
`qh_code_chroma_smoothing_keeps_colour_beside_a_glint_and_a_silhouette` runs the product function on
the same synthetic input.

`guided` is the prototype: the same Gaussian, but each neighbour's difference weighted by how alike
its green is in log terms (a cross-bilateral on ln G, range sigma `RANGE`), so a glint does not lend
its colour to the body beside it and a body does not lend its colour to the ground.
"""
import sys

import numpy as np

SIGMA = 1.0
RANGE = 0.25  # ln-green range sigma of the prototype
EPS = 1e-4    # floor under green for the log, in normalised units


def taps(sigma=SIGMA):
    r = int(np.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
    return r, k / k.sum(dtype=np.float32)


def blur(p):
    r, k = taps()
    h, w = p.shape
    tmp = np.zeros_like(p)
    for t, kv in enumerate(k):
        idx = np.clip(np.arange(w) + t - r, 0, w - 1)
        tmp += kv * p[:, idx]
    out = np.zeros_like(p)
    for t, kv in enumerate(k):
        idx = np.clip(np.arange(h) + t - r, 0, h - 1)
        out += kv * tmp[idx, :]
    return out


def smooth_chroma(rgb):
    out = rgb.copy()
    for c in (0, 2):
        out[..., c] = rgb[..., 1] + blur(rgb[..., c] - rgb[..., 1])
    return out


def guided(rgb):
    r, k = taps()
    h, w, _ = rgb.shape
    lg = np.log(np.maximum(rgb[..., 1], EPS))
    out = rgb.copy()
    num = {0: np.zeros((h, w), np.float64), 2: np.zeros((h, w), np.float64)}
    den = np.zeros((h, w), np.float64)
    pad = lambda a: np.pad(a, ((r, r), (r, r)), mode='edge')
    lgp = pad(lg)
    dp = {c: pad(rgb[..., c] - rgb[..., 1]) for c in (0, 2)}
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sw = k[dy + r] * k[dx + r]
            nb = lgp[r + dy:r + dy + h, r + dx:r + dx + w]
            wt = sw * np.exp(-0.5 * ((nb - lg) / RANGE) ** 2)
            den += wt
            for c in (0, 2):
                num[c] += wt * dp[c][r + dy:r + dy + h, r + dx:r + dx + w]
    for c in (0, 2):
        out[..., c] = rgb[..., 1] + (num[c] / den).astype(np.float32)
    return out


def synthetic():
    body = np.array([0.05, 0.25, 0.04], np.float32)
    glint = np.array([4.0, 4.0, 4.0], np.float32)
    n = 41
    img = np.tile(body, (n, n, 1))
    img[20:22, 20:22] = glint
    for name, f in (('product', smooth_chroma), ('guided', guided)):
        o = f(img)
        print(f'glint, {name}: x, R/G B/G (input 0.200 0.160 on the body, 1.000 1.000 on the glint)')
        for x in (17, 18, 19, 20):
            p = o[20, x]
            print(f'  x {x}: {p[0] / p[1]:.3f} {p[2] / p[1]:.3f}')
    img = np.zeros((n, n, 3), np.float32)
    img[:, :20] = body
    for name, f in (('product', smooth_chroma), ('guided', guided)):
        o = f(img)
        print(f'silhouette, {name}: x, RGB (body x < 20, ground 0 from x = 20)')
        for x in (17, 18, 19, 20, 21, 22):
            p = o[20, x]
            print(f'  x {x}: [{p[0]:+.4f} {p[1]:+.4f} {p[2]:+.4f}]')
    # Noise: does the guided filter still quiet red and blue on a flat body?
    rng = np.random.default_rng(7)
    flat = np.tile(body, (256, 256, 1)) + rng.normal(0, [0.01, 0.004, 0.01], (256, 256, 3)).astype(np.float32)
    for name, f in (('none', lambda a: a), ('product', smooth_chroma), ('guided', guided)):
        o = f(flat)[8:-8, 8:-8]
        print(f'flat noise, {name}: sd R {o[..., 0].std():.5f} B {o[..., 2].std():.5f}')


if __name__ == '__main__':
    if sys.argv[1] == 'synthetic':
        synthetic()
