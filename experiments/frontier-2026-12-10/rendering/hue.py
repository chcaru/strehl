"""Colour through the curve: hue and chroma of real subject colours against exposure, product chain against
the luminance chain.

Samples: the mean chromaticity of small patches of the masters (placed linear BT.709, normalised to luminance 1).
Each is scaled to luminance 2^e for e = -7 .. +5 stops (placed units: 1 = white) and pushed through:
  P  the product finish: shoulder on the largest channel (knee 0.8), gamut knee, grey blend, per-channel
     sRGB code and per-channel contrast curve
  L  the proposed finish: exponential shoulder on luminance at the same knee (so only the colour path
     differs), gamut knee, grey blend, contrast curve on luminance
  Lo L with the out-of-range colour brought in along constant OKLab hue (chroma scaled at the tone-mapped
     lightness) instead of the linear grey blend
Reported per sample and chain: OKLab hue (degrees) drift over the exposure sweep relative to the hue at
-3 stops, and chroma relative to the no-curve chroma at the same output lightness.
"""
import json
import sys
import numpy as np
import rl, pipe

PATCHES = {
    'scarab': [('gold granule', 5900, 3100, 3), ('green granule', 5540, 3320, 3), ('red-brown leg', 2700, 1500, 9), ('blue tarsus', 1100, 2800, 9),
               ('green femur rim', 3160, 1560, 5), ('brown scutellum', 2850, 3168, 21)],
    'bfly8': [('orange scales', 1500, 2400, 21), ('pink scales', 2400, 3300, 21), ('yellow-green scales', 6900, 2700, 21), ('cyan scales', 600, 500, 21),
              ('blue-black', 4200, 1500, 21), ('tan hair', 8200, 4900, 21)],
}
CONTRAST, KNEE = 0.55, 0.8


def chain_P(p, limit):
    return rl.finish(p, KNEE, limit, CONTRAST)


def chain_L(p, limit, oklab=False):
    Y = np.maximum(rl.luma(p), 1e-12)
    v = p * (pipe.exp_shoulder(Y, KNEE) / Y)[..., None]
    v = rl.knee_fn(v, limit)
    if oklab:
        v = oklab_fit(v)
    else:
        v = rl.gamut_map(v)
    yl = np.maximum(rl.luma(v), 1e-12)
    g = rl.srgb_decode(rl.style(rl.srgb_encode(yl), CONTRAST)) / yl
    v = v * g[..., None]
    v = oklab_fit(v) if oklab else rl.gamut_map(v)
    return rl.srgb_encode(v)


def oklab_fit(v):
    """Bring linear RGB into 0..1 by scaling OKLab chroma at constant lightness and hue (bisection)."""
    v = np.asarray(v, np.float64)
    out = v.copy()
    bad = np.any((v < 0) | (v > 1), -1)
    if not bad.any():
        return out
    lab = rl.oklab(v[bad])
    lab[:, 0] = np.minimum(lab[:, 0], 1.0)
    lo, hi = np.zeros(len(lab)), np.ones(len(lab))
    for _ in range(22):
        mid = 0.5 * (lo + hi)
        t = lab.copy()
        t[:, 1:] *= mid[:, None]
        rgb = rl.oklab_inv(t)
        ok = np.all((rgb >= -1e-6) & (rgb <= 1 + 1e-6), -1)
        lo = np.where(ok, mid, lo)
        hi = np.where(ok, hi, mid)
    t = lab.copy()
    t[:, 1:] *= lo[:, None]
    out[bad] = np.clip(rl.oklab_inv(t), 0, 1)
    return out


def main():
    res = {}
    for name, patches in PATCHES.items():
        m = rl.Master(rl.SCRATCH / 'm' / name / 'master.tiff')
        limit = m.limit()
        for label, x, y, s in patches:
            c = m.place(m.crop(x, y, s, s)).reshape(-1, 3).astype(np.float64)
            # the brighter half of the patch, mean chromaticity
            yy = rl.luma(c)
            c = c[yy >= np.median(yy)].mean(0)
            c = c / rl.luma(c)
            ev = np.arange(-7, 5.01, 0.5)
            p = c[None, :] * (2.0 ** ev)[:, None]
            rows = {}
            for tag, fn in (('P', lambda q: chain_P(q, limit)), ('L', lambda q: chain_L(q, limit)), ('Lo', lambda q: chain_L(q, limit, True))):
                d = rl.srgb_decode(np.clip(fn(p.astype(np.float32)), 0, 1)).astype(np.float64)
                h, ch, L = rl.hue_chroma(d)
                h0, _, _ = rl.hue_chroma(p[ev == -3.0])
                dh = (h - h0 + 180) % 360 - 180
                rows[tag] = {'hue_drift': dh.tolist(), 'chroma': ch.tolist(), 'L': L.tolist(), 'rgb': d.tolist()}
            res['%s: %s' % (name, label)] = {'chromaticity': c.tolist(), 'ev': ev.tolist(), **rows}
            def fmt(tag, key, sel):
                a = np.array(rows[tag][key])
                return ' '.join('%6.1f' % v if key == 'hue_drift' else '%6.3f' % v for v in a[sel])
            sel = [int(np.argmin(np.abs(ev - e))) for e in (-5, -3, -1, 0, 1, 2, 3, 5)]
            print('%s: %s  chromaticity %s' % (name, label, np.round(c, 3)))
            for tag in ('P', 'L', 'Lo'):
                print('   %-2s hue drift at -5 -3 -1 0 +1 +2 +3 +5 stops: %s | chroma: %s' % (tag, fmt(tag, 'hue_drift', sel), fmt(tag, 'chroma', sel)))
    (rl.SCRATCH.parent.parent.parent / 'dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/rendering/results').mkdir(exist_ok=True) if False else None
    import pathlib
    out = pathlib.Path(__file__).resolve().parent / 'results'
    out.mkdir(exist_ok=True)
    (out / 'hue.json').write_text(json.dumps(res))


main()
