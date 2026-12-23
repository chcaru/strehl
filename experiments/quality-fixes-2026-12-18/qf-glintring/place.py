"""One place seen in its own single planes, beside the arms.   python place.py <subject> x,y <crop px> OUT.tiff [most planes] [first,last plane]

Reads the planes the depth map names at the place (10th to 90th percentile of the crop, two more each side; only planes with a short
exposure, evenly thinned to at most 9), as planescan.py does, in the master's colours by measure.py's matrix. OUT.tiff is a float
strip: the planes in order, then default, ring and the other arms, each <crop px> wide. The printed line names the planes and how
much fine detail each has within 12 px of the place."""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as nd

import planescan as P

G = P.G


def main(name, at, size, out, most=9, span=None):
    x, y = (int(v) for v in at.split(','))
    n = int(size)
    s = json.load(open(G / 'scan' / (name + '.json')))
    fit = G / 'measure' / (name + '.json')
    M = np.array(json.load(open(fit if fit.exists() else G / 'measure' / 'sternA.json'))['matrix'], np.float32)      # same camera: colours nearly right, brightness set below
    dep = [p for p in (pathlib.Path(a).parent / 'result.depth.tif' for a in s['arms'].values()) if p.exists()][0]
    f = tifffile.imread(dep)[0]
    c = f[max(y - n // 2, 0) // 16:(y + n // 2) // 16 + 1, max(x - n // 2, 0) // 16:(x + n // 2) // 16 + 1]
    lo, hi = (np.percentile(c, 10) - 2, np.percentile(c, 90) + 2) if not span else (float(v) for v in span.split(','))
    w = P.placements(s['map'])
    have = [p for p in s['planes'] if p['index'] in w and lo <= p['index'] <= hi and (p['shorts'] or not any(q['shorts'] for q in s['planes']))]
    if len(have) > int(most):
        have = [have[i] for i in np.linspace(0, len(have) - 1, int(most)).round().astype(int)]
    oy, ox = np.mgrid[-(n // 2):n - n // 2, -(n // 2):n - n // 2]
    strip, note = [], []
    for p in have:
        rgb = P.demosaic(P.fused(p['base'], p['shorts'])[0])
        ar, ai, bx, by = w[p['index']]
        X, Y = (x + ox + .5 - P.SW / 2) * s['cover'], (y + oy + .5 - P.SH / 2) * s['cover']
        c = cv2.remap(rgb, (ar * X - ai * Y + 2 * bx + P.SW / 2 - .5).astype(np.float32), (ai * X + ar * Y + 2 * by + P.SH / 2 - .5).astype(np.float32), cv2.INTER_CUBIC) @ M
        if not fit.exists():
            c *= np.median(tifffile.memmap(s['arms']['default'])[y - n // 2:y - n // 2 + n, x - n // 2:x - n // 2 + n, 1]) / np.median(c[..., 1])
        g = np.sqrt(np.maximum(c[..., 1], 0) + .01)
        e = np.abs(nd.gaussian_filter(g, .8) - nd.gaussian_filter(g, 2))[np.hypot(oy, ox) < 12].mean()
        strip.append(c)
        note.append((p['index'], round(float(e), 4)))
    for a, q in s['arms'].items():
        if a in ('default', 'ring', 'rim', 'both', 'off') and pathlib.Path(q).exists():
            strip.append(np.array(tifffile.memmap(q)[y - n // 2:y - n // 2 + n, x - n // 2:x - n // 2 + n, :3]))
            note.append(a)
    tifffile.imwrite(out, np.concatenate(strip, 1).astype(np.float32), photometric='rgb')
    print(name, at, note)


if __name__ == '__main__':
    main(*sys.argv[1:])
