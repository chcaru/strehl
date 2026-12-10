"""Same-exposure control for analyse.py: consecutive frames of ONE exposure (A8's 1.6 s frames, A8's 0.4 s,
E8's 0.4 s ISO 3200) through the same pair(): if the hand-over swings as much between two identical
exposures as between 1.6 s and 0.4 s, the disagreement is the frames' movement, not the exposure.
Also the lamp-off frames' black-subtracted mean (dark offset per exposure).

  python same.py <lb.json> <out.json>     (after analyse.py restored the RAWs)
"""
import json
import pathlib
import sys

import numpy as np

import analyse

rec = json.loads(pathlib.Path(sys.argv[1]).read_text())
out = {}
for tag, parity, name in (('A8', 0, '1.6 s ISO 800'), ('A8', 1, '0.4 s ISO 800'), ('E8', 0, '0.4 s ISO 3200'),
                          ('E8', 1, '0.1 s ISO 3200'), ('A7', 0, '1.6 s ISO 800 (plane 7)')):
    files = sorted((analyse.RAWDIR / tag).glob('*.ARW'))[parity::2]
    frames = [analyse.load(f) for f in files]
    rows = []
    for a, b in zip(frames, frames[1:]):
        p = analyse.pair(a, b)
        rows.append({k: p[k] for k in ('shift_px', 'k', 'handover', 'handover_spread', 'handover_sites', 'curve')})
        print('%-26s shift %-18s k %.4f handover %.4f (spread %.3f, %d sites)' % (
            name, p['shift_px'], p['k'], p['handover'], p['handover_spread'], p['handover_sites']), flush=True)
    out[tag + '-' + str(parity)] = {'exposure': name, 'pairs': rows}
dark = []
for f, t in zip(sorted((analyse.RAWDIR / 'D8').glob('*.ARW')), rec['arms']['D8']['seconds']):
    g = analyse.load(f)[0]
    dark.append({'file': f.name, 'seconds': t, 'mean_dn': round(float(g.mean()), 3), 'p99_dn': float(np.percentile(g, 99))})
    print('dark', f.name, t, 's mean %.3f DN p99 %.1f' % (dark[-1]['mean_dn'], dark[-1]['p99_dn']))
out['dark'] = dark
pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
