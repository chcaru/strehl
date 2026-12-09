"""Strata of fold_rawref.py results by the RAW through-focus B1 width (a proxy for depth spread inside the
tile: a tile spanning several depths has a wider through-focus curve than the band's intrinsic width).

  python rawref_strata.py <fold_rawref json> <capture reference json>
"""
import json
import sys

import numpy as np

r = json.load(open(sys.argv[1]))
ref = json.load(open(sys.argv[2]))
tiles = ref['tiles'] if isinstance(ref, dict) else ref
fw = {(t['j'], t['i']): (t['fwhm_units'][0] if isinstance(t['fwhm_units'], list) else t['fwhm_units']) for t in tiles}
rows = [x for x in r['per_tile'] if (np.array(x['S_ref']) > 0).all()]
w = np.array([fw[(x['j'], x['i'])] for x in rows], float)
Tc = np.sqrt(np.array([x['P_contrast'] for x in rows]) / np.array([x['S_ref'] for x in rows]))
q = np.nanpercentile(w, [33.3, 66.7])
out = {}
for name, sel in (('narrowest third', w <= q[0]), ('middle third', (w > q[0]) & (w <= q[1])), ('widest third', w > q[1])):
    out[name] = {'tiles': int(sel.sum()), 'B1_fwhm_units_median': float(np.median(w[sel])),
                 'T_c_median_B1_B2_B3': [round(float(np.median(Tc[sel, b])), 3) for b in range(3)],
                 'T_c_p25_p75_B1': [round(float(np.percentile(Tc[sel, 0], p)), 3) for p in (25, 75)]}
print(json.dumps(out, indent=1))
