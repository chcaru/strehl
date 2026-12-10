"""Fusion lane: engine arms scored by their own even / odd half-stack masters (green, the lane's tiles).

  python enghalves.py <name> <run.json> <reference arm> <arm> [<arm> ...]

Tiles: the subject tiles the run kept. Per arm: signal (cross spectrum of the even and odd masters) and noise
(auto - cross) per ring; against the reference arm: delivered signal, noise as delivered and noise at matched
MTF per band; and the dark level: mean of the pixels the reference's full... (halves' mean) puts under its
10th percentile, minus the reference's there, over the tile median.
"""
import json
import sys

import numpy as np

import core
import fz

name, runp, ref = sys.argv[1], sys.argv[2], sys.argv[3]
arms = [ref] + sys.argv[4:]
R = json.load(open(runp))
tiles = [(t['t'], t['level']) for t in R['tiles']]
score = core.Score()
dark = {a: [] for a in arms}
c = slice(fz.M, fz.M + fz.T)
A = {a: (fz.load(name, a + '-even'), fz.load(name, a + '-odd')) for a in arms}
for t, level in tiles:
    refimg = 0.5 * (np.asarray(A[ref][0][t, :, :, 1], float) + np.asarray(A[ref][1][t, :, :, 1], float))[c, c]
    dk = refimg <= np.percentile(refimg, 10)
    for a in arms:
        e, o = np.asarray(A[a][0][t, :, :, 1], float), np.asarray(A[a][1][t, :, :, 1], float)
        score.add_img(a, e, o, level)
        m = 0.5 * (e + o)[c, c]
        dark[a].append((m[dk].mean() - refimg[dk].mean()) / np.median(refimg))
rows = score.table(ref)
print('%d tiles, reference arm %s' % (len(tiles), ref))
print('| arm | signal B1 / B2 / B3 | noise as delivered | noise at matched MTF | dark level shift, median and worst tile (of the tile median) |')
print('| --- | --- | --- | --- | --- |')
for a in arms:
    r = rows[a]
    print('| %s | %s | %s | %s | %+.4f, %+.4f |' % (a, fz.fmt(r['signal_rel'], '%.2f'), fz.fmt(r['noise_rel'], '%.2f'), fz.fmt(r['noise_at_matched_mtf'], '%.2f'),
                                              float(np.median(dark[a])), float(dark[a][int(np.argmax(np.abs(dark[a])))])))
# ground tiles: level and noise
meta = fz.meta(name)
g = [t for t, m in enumerate(meta) if m['kind'] == 'ground']
for a in arms:
    lv = [0.5 * (np.asarray(A[a][0][t, :, :, 1], float) + np.asarray(A[a][1][t, :, :, 1], float))[c, c] for t in g]
    df = [(np.asarray(A[a][0][t, :, :, 1], float) - np.asarray(A[a][1][t, :, :, 1], float))[c, c] for t in g]
    print('ground tiles, %s: mean %.6f, 99th percentile %.6f, rms of (even - odd) %.6f (master units)' % (
        a, float(np.mean([v.mean() for v in lv])), float(np.mean([np.percentile(v, 99) for v in lv])), float(np.sqrt(np.mean([np.mean(d ** 2) for d in df])))))
