"""Row-band (and column-band) ratio maps: for consecutive same-exposure frames and for the long/short
pairs, the median ratio of 4x4 cells (both well exposed, L < 0.45 pin) in 12 horizontal bands and 12
vertical bands, over the frame's own median ratio. An electronic (rolling) shutter under a lamp whose
output changes during the exposure makes the ratio vary by ROW; motion or blur does not do that.

  python bands.py <out.json>     (after analyse.py restored the RAWs)
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import analyse

N = 12


def bands(L, S):
    gl, pin = L[0], L[1]
    gs = S[0]
    dy, dx = analyse.shift_of(gl, gs)
    gs = ndimage.shift(gs, (dy, dx), order=1, mode='nearest')
    ch, cw = gl.shape[0] // 4, gl.shape[1] // 4
    cl = gl[:ch * 4, :cw * 4].reshape(ch, 4, cw, 4)
    cs = gs[:ch * 4, :cw * 4].reshape(ch, 4, cw, 4)
    ok = (cl.max(axis=(1, 3)) < 0.45 * pin) & (cs.mean(axis=(1, 3)) > 40)
    r = np.where(ok, cl.mean(axis=(1, 3)) / np.maximum(cs.mean(axis=(1, 3)), 1e-3), np.nan)
    k = np.nanmedian(r)
    rows = [np.nanmedian(b) / k for b in np.array_split(r, N, axis=0)]
    cols = [np.nanmedian(b) / k for b in np.array_split(r, N, axis=1)]
    return float(k), [round(float(v), 4) for v in rows], [round(float(v), 4) for v in cols]


out = {}
for tag in ('A8', 'A7', 'E8', 'S8'):
    files = sorted((analyse.RAWDIR / tag).glob('*.ARW'))
    fr = [analyse.load(f) for f in files]
    for name, a, b in ([('L/S %d' % i, fr[2 * i], fr[2 * i + 1]) for i in range(len(fr) // 2)]
                       + [('L/L %d' % i, fr[2 * i], fr[2 * i + 2]) for i in range(len(fr) // 2 - 1)]
                       + [('S/S %d' % i, fr[2 * i + 1], fr[2 * i + 3]) for i in range(len(fr) // 2 - 1)]):
        k, rows, cols = bands(a, b)
        out['%s %s' % (tag, name)] = {'k': k, 'rows': rows, 'cols': cols}
        print('%s %-6s k %.4f rows %s' % (tag, name, k, ' '.join('%.3f' % v for v in rows)))
        print('%s %-6s          cols %s' % (tag, '', ' '.join('%.3f' % v for v in cols)), flush=True)
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
