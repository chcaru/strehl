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
import re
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


SRGB_TO_XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                        [0.2126729, 0.7151522, 0.0721750],
                        [0.0193339, 0.1191920, 0.9503041]])


def cam_from_srgb(log_path):
    """strehl-core color.rs camera_to_srgb, steps 1-2: row-normalised xyz_to_cam . sRGB_to_XYZ, from the
    'XYZ->cam rows' line of the render log (4 decimals)."""
    line = next(l for l in open(log_path, encoding='utf-8', errors='replace') if 'XYZ->cam rows' in l)
    v = np.array([float(x) for x in re.findall(r'-?\d+\.\d+', line.split('rows:')[1])]).reshape(3, 3)
    m = v @ SRGB_TO_XYZ
    return m / m.sum(axis=1, keepdims=True)


def read_crop(path, x, y, s):
    import tifffile
    return np.ascontiguousarray(tifffile.memmap(path, mode='r')[y:y + s, x:x + s]).astype(np.float32)


def disk_dilate(mask, r):
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out |= np.roll(np.roll(mask, dy, 0), dx, 1)
    return out


def lin_to_oklab(c):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return np.cbrt(c @ m1.T) @ m2.T


def pair(default_master, raw_master, log_path, x, y, s, prefix):
    import imagecodecs
    c = cam_from_srgb(log_path)
    ci = np.linalg.inv(c)
    d = read_crop(default_master, x, y, s)
    r = read_crop(raw_master, x, y, s)
    cam_r = r @ c.T
    mirror = smooth_chroma(cam_r) @ ci.T
    gd = guided(cam_r) @ ci.T
    y709 = np.array([0.2126, 0.7152, 0.0722])
    lum = r @ y709
    # Control: the mirror of the product's smoothing on the raw arm against the default arm.
    err = np.abs(mirror - d) / np.maximum(np.abs(d), 1e-3)
    print(f'mirror vs default arm: median rel. diff {np.median(err):.2e}, share under 1e-3 {np.mean(err < 1e-3):.4f}')
    # Rings: glints (raw-arm luminance over 4x the crop's 90th percentile of the visible picture), and the
    # silhouette (the visible picture's edge against the ground).
    vis = lum > 0.02 * np.percentile(lum, 99)
    glint = lum > 4 * np.percentile(lum[vis], 90)
    ring = disk_dilate(glint, 2) & ~glint & vis
    far = ~disk_dilate(glint, 8) & vis & ~disk_dilate(~vis, 8)
    edge_in = vis & disk_dilate(~vis, 2) & ~glint
    res = {}
    for name, m in (('ring 1-2 px around glints', ring), ('inner rim 1-2 px of the silhouette', edge_in),
                    ('control: 8 px from glints and the ground', far)):
        if m.sum() == 0:
            continue
        row = []
        for arm, a in (('default', d), ('guided', gd)):
            la, lr = lin_to_oklab(np.maximum(a[m], 0)), lin_to_oklab(np.maximum(r[m], 0))
            diff = la - lr
            ch_a = np.hypot(la[:, 1], la[:, 2]).mean()
            ch_r = np.hypot(lr[:, 1], lr[:, 2]).mean()
            row.append((arm, 100 * diff.mean(0), 100 * diff.std(0) / np.sqrt(m.sum()), ch_a / ch_r))
        res[name] = (int(m.sum()), row)
        print(f'{name}: {m.sum()} px')
        for arm, mu, se, chroma in row:
            print(f'   {arm:8s} - carry raw, mean OKLab x100 dL {mu[0]:+.3f} da {mu[1]:+.3f} db {mu[2]:+.3f} '
                  f'(se {se[0]:.3f} {se[1]:.3f} {se[2]:.3f}); mean chroma ratio {chroma:.3f}')
        neg = (d[m] < 0).any(axis=1).mean()
        print(f'   share with a negative channel: default {neg:.3f}, carry raw {(r[m] < 0).any(axis=1).mean():.3f}, '
              f'guided {(gd[m] < 0).any(axis=1).mean():.3f}')
    # Crops, one display transform: x/white of the crop's 99.9th percentile luminance, clipped, sRGB-coded.
    white = np.percentile(lum, 99.9)
    enc = lambda v: np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055)
    for arm, a in (('default', d), ('carryraw', r), ('guided', gd)):
        img = (enc(np.clip(a / white, 0, 1)) * 255 + 0.5).astype(np.uint8)
        imagecodecs.imwrite(f'{prefix}-{arm}.png', img)
    return res


if __name__ == '__main__':
    if sys.argv[1] == 'synthetic':
        synthetic()
    elif sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]),
             sys.argv[8])
