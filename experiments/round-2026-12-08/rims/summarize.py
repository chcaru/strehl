"""Summarise anchor.py's output: per class, sums over tiles of E_tot, E_exp, E_res; each arm over
off; a 90 % bootstrap interval over tiles (2000 resamples) of the E_exp and E_tot ratios; and the
focus probe (off's and on's E_exp against frame k + d over the same tiles' E_exp against own,
and on over off against frame k + d: a shared-noise bias with the own frame would show as on/off falling
away from d = 0).

  python summarize.py <anchor out.json> [classes ...]
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
classes = sys.argv[2:] or ['core', 'ring', 'outside', 'ring_edge', 'ring_disc', 'ring_clear', 'core_edge', 'core_other']
tiles = [t for t in d['tiles'] if 'own' in t]
rng = np.random.default_rng(0)
print('tiles', len(tiles), 'white', d['white'])
for c in classes:
    rows = [t['own'][c] for t in tiles if c in t['own'] and all(v is not None for v in t['own'][c].values())]
    if not rows:
        continue
    arms = list(rows[0])
    E = {a: np.array([r[a][:3] for r in rows]) for a in arms}  # tiles x (tot, exp, res)
    n = sum(r['off'][3] for r in rows)
    off = E['off'].sum(0)
    print(f'\n{c}: {len(rows)} tiles, {n} px; off E_exp/E_tot = {off[1] / off[0]:.3f} (the frame-explained share)')
    print(f'  {"arm":16s} {"tot":>7s} {"exp":>7s} {"res":>7s}   exp 90% CI        tot 90% CI')
    idx = rng.integers(0, len(rows), (2000, len(rows)))
    for a in arms:
        if a == 'off':
            continue
        s = E[a].sum(0)
        r = s / off
        be = E[a][idx, 1].sum(1) / E['off'][idx, 1].sum(1)
        bt = E[a][idx, 0].sum(1) / E['off'][idx, 0].sum(1)
        print(f'  {a:16s} {r[0]:7.4f} {r[1]:7.4f} {r[2]:7.4f}   [{np.percentile(be, 5):.4f}, {np.percentile(be, 95):.4f}]  '
              f'[{np.percentile(bt, 5):.4f}, {np.percentile(bt, 95):.4f}]')
    # focus probe
    pr = {}
    for t in tiles:
        if c not in t['own']:
            continue
        for k, v in t.items():
            if k.startswith('d') and c in v and v[c].get('off') and v[c].get('on'):
                pr.setdefault(k, [0, 0, 0, 0, 0])
                pr[k][0] += v[c]['off'][1]
                pr[k][1] += t['own'][c]['off'][1]
                pr[k][2] += v[c]['on'][1]
                pr[k][3] += t['own'][c]['on'][1]
                pr[k][4] += 1
    if pr:
        print('  probe (E_exp vs frame k+d over E_exp vs own, same tiles): ' + ', '.join(
            f'{k}: off {v[0] / v[1]:.3f} on {v[2] / v[3]:.3f} on/off {v[2] / v[0]:.3f} ({v[4]} t)' for k, v in sorted(pr.items(), key=lambda kv: int(kv[0][1:]))))
