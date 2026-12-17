"""Lane step0-analysis: four-shot against single shot by band, from detail-single.json (same scale, equal light).

    python -I single_bands.py <detail-single.json>

Per band in cycles/px: the signal power ratio S(four)/S(single) (the square of the transfer ratio on the same
subject), the noise power ratio N(four)/N(single) of one half-stack each, in contrast units (each tile over its mean,
so the masters' different normalisation per exposure cancels), and the S/N of each.
"""
import json
import sys

import numpy as np

r = json.loads(open(sys.argv[1]).read())['readings']['none']
e = np.arange(0.0, 0.5 + 1e-9, 0.0125)
mid = 0.5 * (e[:-1] + e[1:])
Sc, Nc, Sw, Nw = (np.array(r[k]) for k in ('S_close', 'N_close', 'S_wide', 'N_wide'))
print('| band, cycles/px | S four / S single | N four / N single | S/N four | S/N single |')
print('| --- | --- | --- | --- | --- |')
for lo, hi in ((0.05, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.50)):
    k = (mid >= lo) & (mid < hi)
    print('| %.2f-%.2f | %.2f | %.2f | %.1f | %.1f |' % (lo, hi, Sc[k].sum() / Sw[k].sum(), Nc[k].sum() / Nw[k].sum(),
                                                       Sc[k].sum() / Nc[k].sum(), Sw[k].sum() / Nw[k].sum()))
