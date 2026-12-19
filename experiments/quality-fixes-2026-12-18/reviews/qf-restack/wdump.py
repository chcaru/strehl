"""Review qf-restack: read the pyramid's weight dump (STREHL_PYRAMID_WEIGHT_DUMP) in the speckle's boxes.

    python -I wdump.py <prefix> [<prefix> ...]

For each prefix (one CPU-fold render) and each band k: in the ladder master's two boxes (the band's right edge,
where the speckle lies, master (5500..5580, 4760..4990), and the control inside the band, (5440..5490, same
rows)), mapped to band k's grid by its size against the master's 9504 x 6336: the median participation ratio
n_eff (how many frames effectively average at a coefficient; 1 is winner-take-all), the median winner's share,
and the winner frames' spread (the 10th to 90th percentile of the winning frame label).
"""
import json
import sys

import numpy as np

BOXES = {'edge': (5500, 4760, 80, 230), 'inside': (5440, 4760, 50, 230)}

for prefix in sys.argv[1:]:
    dims = json.load(open(prefix + '-dims.json', encoding='utf-8'))
    labels = dims.get('labels')
    print('%s: %d frames' % (prefix, dims['frames']))
    for b in dims['bands'][:6]:
        k, w, h = b['k'], b['w'], b['h']
        sx, sy = w / 9504.0, h / 6336.0
        neff = np.fromfile('%s-b%d-neff.f32' % (prefix, k), '<f4').reshape(h, w)
        conc = np.fromfile('%s-b%d-conc.f32' % (prefix, k), '<f4').reshape(h, w)
        arg = np.fromfile('%s-b%d-arg.i32' % (prefix, k), '<i4').reshape(h, w)
        parts = []
        for name, (x, y, bw, bh) in BOXES.items():
            xs = slice(int(x * sx), max(int(x * sx) + 1, int((x + bw) * sx)))
            ys = slice(int(y * sy), max(int(y * sy) + 1, int((y + bh) * sy)))
            a = arg[ys, xs].ravel()
            if labels:
                a = np.array([labels[i] if 0 <= i < len(labels) else -1 for i in a])
            parts.append('%s n_eff %.2f share %.2f winners p10-p90 %s-%s' % (
                name, np.nanmedian(neff[ys, xs]), np.nanmedian(conc[ys, xs]), *np.percentile(a, [10, 90]).astype(int)))
        print('  band %d (%d x %d, exponent %s): %s' % (k, w, h, b.get('exponent'), ' | '.join(parts)))
