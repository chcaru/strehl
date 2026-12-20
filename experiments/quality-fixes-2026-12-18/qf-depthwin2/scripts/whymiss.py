"""qf-depthwin2: an evaluation, never a mask input. Which of window3.py's tests leave a glare set's cells out.

    python -I whymiss.py <window dir> <glare.npz (reviewer's format)>

Per cell touched by the glare set (16 master px cells): windowed by the preview depth (ok), q >= q0, e >= e0, a
candidate, in the core, fused, m > 0. Also the q and e distribution over the glare cells.
"""
import json
import pathlib
import sys

import numpy as np

d = pathlib.Path(sys.argv[1])
z = np.load(d / 'mask.npz')
prm = json.loads((d / 'window.json').read_text())['params']
g = np.load(sys.argv[2])
sh = tuple(g['shape'])
gl = np.unpackbits(g['mask'])[:sh[0] * sh[1]].reshape(sh).astype(bool)
ch, cw = z['m'].shape
gc = gl[:ch * 16, :cw * 16].reshape(ch, 16, cw, 16).any(axis=(1, 3))
q, e, ok = z['q'], z['e'], z['ok']
cand = ok & (q >= prm['q0']) & (e >= prm['e0'])
print('glare cells %d' % gc.sum())
for name, a in (('ok (windowed)', ok), ('q >= q0', ok & (q >= prm['q0'])), ('e >= e0', ok & (e >= prm['e0'])),
                ('candidate', cand), ('core', z['core']), ('fused', z['fused']), ('m > 0', z['m'] > 0),
                ('m = 1', z['m'] >= 1)):
    print('  %-14s %.3f' % (name, (a & gc).sum() / gc.sum()))
s = gc & ok
print('over windowed glare cells: q p10 %.2f p50 %.2f p90 %.2f; e p10 %.4f p50 %.4f p90 %.4f' % (
    *np.nanpercentile(q[s], [10, 50, 90]), *np.nanpercentile(e[s], [10, 50, 90])))
