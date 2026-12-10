"""Veil lane: orientation pictures of one extracted plane (block-8 means of the half-res planes).

  python look.py <extract dir> <plane> <out prefix>

Writes <prefix>-tone.png (green, square-root tone, white at the 99.9th percentile of the base),
<prefix>-ground.png (green, linear, black 0 DN, white GROUND_WHITE DN: the ground's own structure)
and prints level statistics. One sample per 16 x 16 photosites.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

GROUND_WHITE = 16.0

d, plane, prefix = pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
base = np.load(d / ('p%03d-base.npy' % plane))
hdr_path = d / ('p%03d-hdr.npy' % plane)
hdr = np.load(hdr_path) if hdr_path.exists() else base


def b8(a):
    h, w = a.shape[-2:]
    return a[..., :h // 8 * 8, :w // 8 * 8].reshape(a.shape[:-2] + (h // 8, 8, w // 8, 8)).mean((-3, -1))


g = b8(base[1])
gh = b8(hdr[1])
white = np.percentile(g, 99.9)
Image.fromarray((np.clip(g / white, 0, 1) ** 0.5 * 255).astype(np.uint8)).save(prefix + '-tone.png')
Image.fromarray((np.clip(g / GROUND_WHITE, 0, 1) * 255).astype(np.uint8)).save(prefix + '-ground.png')
print('plane', plane, 'green DN percentiles 1/5/25/50/75/95/99/99.9:',
      np.round(np.percentile(g, [1, 5, 25, 50, 75, 95, 99, 99.9]), 2))
print('frame mean green: base %.2f DN, hdr %.2f DN; hdr max %.0f DN (base units)' % (g.mean(), gh.mean(), hdr[1].max()))
print('frame mean R, G, B (hdr): %.2f %.2f %.2f' % tuple(b8(hdr[c]).mean() for c in range(3)))
j = d / ('p%03d.json' % plane)
if j.exists():
    r = json.loads(j.read_text())
    print('base', r['base']['shutter'], 's; tiers', [(t['shutter'], round(t['ratio_green'], 2), [round(v, 2) for v in t['ratio_rgb']], t['nominal']) for t in r['tiers']])
