"""Compare arms with fold_rawref.py outputs on the same tiles, by through-focus width stratum.

  python rrsumm.py <tag> <reference json> <norm arm> arm...

T_c: contrast-normalised by each arm's own tile mean (the review's T).
T_n: every arm's absolute power divided by the NORM arm's tile mean squared (one gain per tile shared
     by all arms, so light the glint layer adds is not divided out); review row 9 (1)-(2).
mean: arm tile mean / norm arm tile mean (median).
Medians per stratum and band; strata as rawref_strata.py (RAW B1 through-focus width terciles).
"""
import json
import sys

import numpy as np

S = 'C:/strehl-scratch/sw/edges/rr/'
tag, refp, norm = sys.argv[1], sys.argv[2], sys.argv[3]
arms = sys.argv[4:]
ref = json.load(open(refp))
fw = {(t['j'], t['i']): (t['fwhm_units'][0] if isinstance(t['fwhm_units'], list) else t['fwhm_units'])
      for t in ref['tiles']}
D = {a: {(x['j'], x['i']): x for x in json.load(open(f'{S}{tag}-{a}.json'))['per_tile']} for a in set(arms) | {norm}}
keys = sorted(set.intersection(*[set(k for k, x in d.items() if (np.array(x['S_ref']) > 0).all()) for d in D.values()]))
w = np.array([fw[k] for k in keys], float)
q = np.nanpercentile(w, [33.3, 66.7])
strata = {'narrow (depth-pure)': w <= q[0], 'middle': (w > q[0]) & (w <= q[1]), 'wide (straddling)': w > q[1],
          'all': np.ones(len(w), bool)}
print(f'{tag}: {len(keys)} tiles; width terciles {q[0]:.2f} {q[1]:.2f}; norm arm {norm}')
for name, sel in strata.items():
    print(f'\n{name} ({int(sel.sum())} tiles)')
    print('arm'.ljust(9) + 'mean/norm  ' + 'T_c B1 B2 B3'.ljust(24) + 'T_n B1 B2 B3')
    for a in arms:
        rows = [D[a][k] for k, s in zip(keys, sel) if s]
        nrm = [D[norm][k] for k, s in zip(keys, sel) if s]
        Sr = np.array([r['S_ref'] for r in rows])
        Pc = np.array([r['P_contrast'] for r in rows])
        m = np.array([r['mean'] for r in rows])
        mn = np.array([r['mean'] for r in nrm])
        Tc = np.sqrt(Pc / Sr)
        Tn = np.sqrt(Pc * (m / mn)[:, None] ** 2 / Sr)
        print(a.ljust(9) + f'{np.median(m / mn):.3f}      ' +
              ' '.join(f'{v:.3f}' for v in np.median(Tc, 0)).ljust(24) +
              ' '.join(f'{v:.3f}' for v in np.median(Tn, 0)))
