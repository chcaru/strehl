"""Native crops for the owner: the PLA and razor ROIs of each R1 arm at its best focus, side by side, with
one display transform per ROI (black and white levels from the reference arm; gamma 1/2.2). The image is
the mean of the two assembled greens (full resolution, no demosaic, no resampling).

  python crops.py <r1-analysis.json> <reduced root> <out dir> ROI[,ROI...] [--ref f56a] [--size 384]

Best focus per arm and ROI: the group nearest the fitted peak of the ROI's own B2 cross power through
focus (pair power of the crop, one 256 px window at its centre), so no per-band selection.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import bands  # noqa: E402


def best_group(d, roi, n):
    rows = []
    for i in range(n):
        f = d / ('%04d.npz' % i)
        if not f.exists():
            continue
        z = np.load(f)
        a, b = z['crop_%s_a' % roi], z['crop_%s_b' % roi]
        h, w = a.shape
        y0, x0 = (h - 256) // 2, (w - 256) // 2
        p = bands.pair_powers(a[y0:y0 + 256, x0:x0 + 256], b[y0:y0 + 256, x0:x0 + 256])
        rows.append((i, float(p['cross'][0, 0, 1])))
    s = np.array([r[1] for r in rows])
    sm = np.convolve(np.pad(s, 2, mode='edge'), np.ones(5) / 5, mode='valid')
    return rows[int(np.argmax(sm))][0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('analysis')
    ap.add_argument('root')
    ap.add_argument('out')
    ap.add_argument('rois')
    ap.add_argument('--ref', default='f56a')
    ap.add_argument('--size', type=int, default=384)
    a = ap.parse_args()
    an = json.load(open(a.analysis))
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    labels = list(an['arms'])
    for roi in a.rois.split(','):
        imgs = {}
        for lab in labels:
            d = pathlib.Path(a.root) / lab
            G = json.load(open(d / 'groups.json'))
            k = best_group(d, roi, len(G))
            z = np.load(d / ('%04d.npz' % k))
            g = 0.5 * (z['crop_%s_a' % roi] + z['crop_%s_b' % roi])
            h, w = g.shape
            s = a.size
            y0, x0 = (h - s) // 2, (w - s) // 2
            imgs[lab] = (g[y0:y0 + s, x0:x0 + s], k, G[k].get('target'))
        lo, hi = np.percentile(imgs[a.ref][0], [0.5, 99.5])
        tiles = []
        meta = {}
        for lab in labels:
            v = np.clip((imgs[lab][0] - lo) / (hi - lo), 0, 1) ** (1 / 2.2)
            u8 = (v * 255 + 0.5).astype(np.uint8)
            Image.fromarray(u8).save(out / ('r1-%s-%s.png' % (roi, lab)))
            tiles.append(u8)
            meta[lab] = {'group': imgs[lab][1], 'focus': imgs[lab][2]}
        strip = np.concatenate([np.pad(t, ((0, 0), (0, 4)), constant_values=255) for t in tiles], 1)
        Image.fromarray(strip).save(out / ('r1-%s-strip.png' % roi))
        (out / ('r1-%s.json' % roi)).write_text(json.dumps({'order': labels, 'display': [float(lo), float(hi)], 'size': a.size,
                                                            'arms': meta}, indent=1))
        print(roi, meta)


if __name__ == '__main__':
    main()
