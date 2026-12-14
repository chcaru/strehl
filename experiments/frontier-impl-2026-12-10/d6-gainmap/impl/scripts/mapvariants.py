"""Lane d6-gainmap: how the map's design changes the HDR side, before any coder loss. From the uncoded renditions
(web/<tag>/sdr.f32, hdr.f32), the decoded HDR side of each design with the map only quantised (no AV1 loss, the
base quantised as color_pass sends it), against the HDR rendition, with the review's deltaE ITP by band.

Designs: bits (8 or 10); the base the map is computed against (the sRGB value, or the 10-bit codes a decoder
rebuilds); the ground's gain (-8 stops, or the content's own minimum).

  python mapvariants.py <tag>
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import roundtrip as R  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
M709_TO_2020 = np.array([[0.627404, 0.329283, 0.043313], [0.069097, 0.919540, 0.011363], [0.016391, 0.088013, 0.895596]])
REG = 1.0 / 16384


def srgb_decode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def quantised(p):
    kr, kb = 0.2126, 0.0722
    yy = kr * p[..., 0] + (1 - kr - kb) * p[..., 1] + kb * p[..., 2]
    y = np.clip(np.round(yy * 1023), 0, 1023) / 1023
    cb = (np.clip(np.round((p[..., 2] - yy) / (2 * (1 - kb)) * 1023) + 512, 0, 1023) - 512) / 1023
    cr = (np.clip(np.round((p[..., 0] - yy) / (2 * (1 - kr)) * 1023) + 512, 0, 1023) - 512) / 1023
    r = y + 2 * (1 - kr) * cr
    b = y + 2 * (1 - kb) * cb
    g = (y - kr * r - kb * b) / (1 - kr - kb)
    return np.clip(np.stack([r, g, b], -1), 0, 1)


def design(sdr, hdr, bits, against_quantised, ground_minus8):
    sq = quantised(sdr)
    s_used = (srgb_decode(sq) if against_quantised else srgb_decode(sdr)) @ M709_TO_2020.T
    s_dec = srgb_decode(sq) @ M709_TO_2020.T          # what a decoder has (before AV1 loss)
    h = hdr / 203.0
    g = np.log2((h + REG) / (np.maximum(s_used, 0) + REG))
    if ground_minus8:
        g = np.where(h <= 0, -8.0, g)
    levels = 2 ** bits - 1
    out = np.empty_like(g)
    info = []
    for c in range(3):
        lo, hi = max(g[..., c].min(), -8.0), max(g[..., c].max(), 0.0)
        lo = min(lo, 0.0)
        k = round(-lo / (hi - lo) * levels) if hi > lo else 0
        step = max(-lo / k if k else 0, hi / (levels - k) if k < levels else 0)
        mn = -k * step
        code = np.clip(np.round((np.clip(g[..., c], mn, mn + levels * step) - mn) / step), 0, levels)
        out[..., c] = mn + code * step
        info.append([round(mn, 3), round(mn + levels * step, 3), round(step, 5)])
    dec = s_dec * np.exp2(out) * 203.0
    return dec, info


def main(tag):
    d = S / 'web' / tag
    info = json.loads((d / 'report.json').read_text())
    w, h = info['renditions']['width'], info['renditions']['height']
    sdr = np.fromfile(d / 'sdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    hdr = np.fromfile(d / 'hdr.f32', '<f4').reshape(h, w, 3).astype(np.float64)
    res = {'tag': tag}
    for bits in (8, 10):
        for q in (False, True):
            for g8 in (False, True):
                dec, rng = design(sdr, hdr, bits, q, g8)
                key = f'bits{bits}-{"quantised" if q else "plain"}-{"ground8" if g8 else "groundnatural"}'
                m = R.hdr_measure(dec, hdr)
                res[key] = {'range': rng, 'ground': R.ground(dec, hdr),
                            **{b: [round(v['dE_ITP_p50_p99'][0], 2), round(v['dE_ITP_p50_p99'][1], 2)] for b, v in m.items()}}
                print(key, json.dumps(res[key]), flush=True)
    (S / 'results' / f'mapvariants-{tag}.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
