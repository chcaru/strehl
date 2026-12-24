"""The finished pictures of finished.py at one place, developed alike.    python -B finishedsheet.py <x,y upright> <side px> <times> <out png>

Rows: the bar's recipe; the same with exposure + 1 and shadows 60. Columns: today, least held, haze rule, haze rule with least held, haze rule + F5 with least held.
Pixels are repeated, never resampled. Prints how far each differs from its 'today' or 'cf', in 8-bit steps of the finished file."""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

P = 'G:/strehl-work/qf-pitfloor/finished/'
x, y = map(int, sys.argv[1].split(','))
n, k = int(sys.argv[2]), int(sys.argv[3])
w = json.load(open(P + 'where.json'))
a, b = y - w['first_uy'] - n // 2, x - w['first_ux'] - n // 2
ARMS = ['today', 'least-held', 'cf', 'cf-least-held', 'cf-f5-least-held']
rows = []
for r in ('bar', 'lifted'):
    cut = {q: np.load(P + '%s-%s.npy' % (r, q), mmap_mode='r')[a:a + n, b:b + n].astype(np.float32) for q in ARMS}
    top = 65535. if max(v.max() for v in cut.values()) > 255 else 255.
    cut = {q: v / top * 255 for q, v in cut.items()}
    for q, o in (('least-held', 'today'), ('cf', 'today'), ('cf-least-held', 'cf'), ('cf-f5-least-held', 'cf')):
        d = np.abs(cut[q] - cut[o]).max(-1)
        print('%-7s %-17s against %-6s steps of 255: median %.1f, 90 %% %.1f, 99 %% %.1f; px over 5 steps %.1f %%; median level %.0f, was %.0f' % (
            r, q, o, *np.percentile(d, [50, 90, 99]), 100 * (d > 5).mean(), np.median(cut[q].max(-1)), np.median(cut[o].max(-1))))
    rows.append(np.concatenate([np.pad(v.round().astype(np.uint8).repeat(k, 0).repeat(k, 1), ((0, 4), (0, 4), (0, 0)), constant_values=128) for v in cut.values()], 1))
Image.fromarray(np.concatenate(rows)).save(sys.argv[4])
