"""Lane step0-analysis: the level per pixel of the close-up against the wide picture on the matched tiles, and the
reading at equal light per area of subject.

    python -I levels_and_equal_light.py <detail out.json> <close half a> <wide half a>

Level: the median over the kept tile pairs of (close tile mean luma / wide tile mean luma), on one half each (both
linear masters, the same normalisation: black and white levels of the camera, the same colour matrix). Light per area
of subject = level per pixel x m squared (DERIVED). At equal light per area of subject the shot-noise-limited S/N of
the close-up would fall by that factor; its f10 is then read at a threshold raised by the same factor (DERIVED; the
same curve, no new measurement). The wide picture's reading is unchanged.
"""
import json
import sys

import numpy as np

import detail as D

r = json.loads(open(sys.argv[1]).read())
ca, wa = D.luma(sys.argv[2]), D.luma(sys.argv[3])
T, Tw, m = r['tile_close'], r['tile_wide'], r['registration']['m']
ratios = []
for cy, cx, y0, x0 in r['pair_list']:
    c = ca[cy - T // 2:cy + T // 2, cx - T // 2:cx + T // 2].mean()
    w = wa[y0:y0 + Tw, x0:x0 + Tw].mean()
    ratios.append(c / w)
lv = float(np.median(ratios))
print('level per pixel, close over wide, median over %d pairs: %.3f (p10 %.3f, p90 %.3f)' % (
    len(ratios), lv, np.percentile(ratios, 10), np.percentile(ratios, 90)))
area = lv * m * m
print('light per area of subject, close over wide: %.3f x %.3f^2 = %.2f (DERIVED)' % (lv, m, area))
base = r['readings']['none']
snr = np.array(base['snr_close'])
for k in (area, 1.0 / lv if lv < 1 else None):
    if k is None:
        continue
    keep = D.THRESH
    D.THRESH = 10.0 * k
    f, why = D.crossing(snr, 0.5)
    D.THRESH = keep
    print('close-up f10 at threshold %.1f (S/N scaled by 1/%.2f): %.4f (%s); ratio to the wide %.3f' % (
        10.0 * k, k, f, why, f / base['f10_wide']))
