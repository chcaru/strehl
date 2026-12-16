"""Lane step-pair: the transfer by where a tile's focus falls between an arm's planes.

    python -I phase.py <pair R__X> <step of the grid> [<pair> <step> ...]

A coarse step should cost most where a surface lies half a step from the nearest plane. For each detail tile (an.py
select; focus from F1's depth map) the distance to the nearest plane of a grid Start + k x step is binned (bins of a
quarter step); median and 10th percentile of T2 per bin. Run the null (F2 against F1) on the same grid as a control:
its T2 should not depend on the coarse grid's phase.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import an  # noqa: E402

sel = an.load_sel()
use = sel['kept'] | sel['flat'] | sel['beyond']
det = (sel['kept'] & ~sel['glint'])[use]
foc = sel['foc'][use]
args = sys.argv[1:]
for name, step in zip(args[::2], args[1::2]):
    step = float(step)
    p = np.load(an.AN / 'pairs' / (name + '.npz'))
    t2 = p['TB2']
    d = np.abs(((foc - an.START) + step / 2) % step - step / 2)
    line = '%-14s grid %4.0f:' % (name, step)
    for lo in np.arange(0, step / 2, step / 8):
        m = det & (d >= lo) & (d < lo + step / 8)
        if m.sum() >= 20:
            line += ' [%4.1f-%4.1f) n %4d med %.4f p10 %.3f |' % (lo, lo + step / 8, m.sum(), np.median(t2[m]),
                                                                 np.percentile(t2[m], 10))
    print(line)
    with open(an.AN / 'phase.log', 'a', encoding='utf-8') as f:
        f.write(line + '\n')
