"""qf-review-depthwin, ruling A: where does the bright-side window lie, per row, under each edge rule?

    python -I vsbright.py <out.txt> <crop dir>

Renders on today's grid (luma): today Coff, v5 (the lane's C5veil, the same map, so shift 0), the judges P41to46
(+27, -8) and P47to52 (+18, -6), the pronotum's frames P10to20 (+55, -13). Rows 4100..4250. Per row: the edge
found by the veil_profile rule (largest rise of the 5 px row mean over 8 px, columns 700..800) on each render;
then v5 / today over +4..+40 px beyond each edge; and the window's mean level in today, the judges and P10to20
(the pronotum is bright in P10to20 and in today; the eye's band is dark in the judges).
Crops: 400 x 320 px native (x 560..960, y 4000..4320), the same transform for all (linear to white 0.12, sRGB).
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0, Y1, X0, X1 = 3900, 4450, 0, 1200
SRC = {
    'today': ('C:/strehl-scratch/impl/qf-review-depthwin/work/Coff/master.tiff', 0, 0),
    'v5': ('C:/strehl-scratch/impl/qf-veilseam/work/C5veil/master.tiff', 0, 0),
    'P41to46': ('C:/strehl-scratch/impl/qf-review-depthwin/work/P41to46/master.tiff', 27, -8),
    'P47to52': ('C:/strehl-scratch/impl/qf-review-depthwin/work/P47to52/master.tiff', 18, -6),
    'P10to20': ('C:/strehl-scratch/impl/qf-review-depthwin/work/P10to20/master.tiff', 55, -13),
}
out = open(sys.argv[1], 'w')
cropdir = sys.argv[2]
os.makedirs(cropdir, exist_ok=True)


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


img = {}
for k, (p, dx, dy) in SRC.items():
    m = tifffile.memmap(p, mode='r')
    img[k] = np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float32).astype(np.float64) @ LUMA
rows = np.arange(4100, 4250) - Y0
edge = {k: S.row_edges(img[k], rows, 700, 800) for k in img}
t, v = img['today'], img['v5']


def win(a, r, c):
    return a[r, c + 4:c + 41].mean()


say('per row (y): edges today / P41to46 / P47to52 / P10to20 / v5; v5/today over +4..+40 beyond each edge '
    '(today, P41to46, P47to52, P10to20); levels in that window under the judge edge: today, judge, P10to20')
ratios = {k: [] for k in ('today', 'P41to46', 'P47to52', 'P10to20')}
for i, r in enumerate(rows):
    es = {k: int(edge[k][i]) for k in edge}
    rr = {k: win(v, r, es[k]) / win(t, r, es[k]) for k in ratios}
    for k in ratios:
        ratios[k].append(rr[k])
    flag = ' <' if min(rr['P41to46'], rr['P47to52']) < 0.95 else ''
    say('y %d: edges %d %d %d %d %d; ratio %.3f %.3f %.3f %.3f; J1 window today %.4f judge %.4f P10to20 %.4f; '
        'J2 window today %.4f judge %.4f P10to20 %.4f%s'
        % (r + Y0, es['today'], es['P41to46'], es['P47to52'], es['P10to20'], es['v5'], rr['today'], rr['P41to46'],
           rr['P47to52'], rr['P10to20'], win(t, r, es['P41to46']), win(img['P41to46'], r, es['P41to46']),
           win(img['P10to20'], r, es['P41to46']), win(t, r, es['P47to52']), win(img['P47to52'], r, es['P47to52']),
           win(img['P10to20'], r, es['P47to52']), flag))
for k, a in ratios.items():
    a = np.array(a)
    say('edge rule %-8s: v5/today median %.3f, min %.3f, rows under 0.95: %d, under 0.99: %d'
        % (k, float(np.median(a)), float(a.min()), int((a < 0.95).sum()), int((a < 0.99).sum())))


def show(a, white=0.12):
    x = np.clip(a / white, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return (x * 255 + 0.5).astype(np.uint8)


cy0, cy1, cx0, cx1 = 4000 - Y0, 4320 - Y0, 560, 960
strip = []
for k in ('today', 'v5', 'P41to46', 'P47to52', 'P10to20'):
    c = show(img[k][cy0:cy1, cx0:cx1])
    Image.fromarray(c).save('%s/%s-x560-y4000-400x320.png' % (cropdir, k))
    strip += [c, np.full((cy1 - cy0, 4), 255, np.uint8)]
Image.fromarray(np.hstack(strip[:-1])).save('%s/strip-today-v5-P41to46-P47to52-P10to20-x560-y4000.png' % cropdir)
out.close()
