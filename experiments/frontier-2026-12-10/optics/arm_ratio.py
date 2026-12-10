"""Optics lane, part 3: compare apertures on any reduced through-focus sweeps (tonight's dense stacks).

  python arm_ratio.py <out.json> <reference label> <label>=<reduced folder> [<label>=<folder> ...]

Each folder is a rig-lane reduction (rig/reduce.py: groups.json and NNNN.npz, the R1 format). The
method is r1_transfer.py's, without a tile class: every tile whose B2 through-focus peak is at
least two planes inside the sweep and above 8x noise in EVERY arm is used; each tile's sweep is
shifted to its own B2 best focus; rings are fitted on the pooled through-focus curve. Printed per
ring: in-focus signal power against the reference arm (the object cancels), the same per second of
exposure (x level ratio x shutter ratio, from the groups' shutters and the tiles' levels), each
ring's best focus against B2, and the B2 width. The subject moves between arms only by drift, so the
same tiles are the same object; a tile whose content changes with focus position (depth inside the
tile) widens its curve in every arm alike.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r1_transfer as rt  # noqa: E402


def load(path):
    d = pathlib.Path(path)
    G = json.load(open(d / 'groups.json'))
    recs, shut = [], []
    for i, g in enumerate(G):
        f = d / ('%04d.npz' % i)
        if not f.exists():
            continue
        z = np.load(f)
        recs.append((float(g['target'] if g.get('target') is not None else g['focus'][0]), z['pair_cross'], z['pair_auto'],
                     z['pair_prof_cross'], z['pair_prof_auto'], z['clip_frac'], z['pair_level'], z['res_global']))
        shut.append(float(g.get('shutter') or 0))
    order = np.argsort([r[0] for r in recs])
    recs = [recs[i] for i in order]
    a = dict(z=np.array([r[0] for r in recs]), S=np.stack([r[1] for r in recs]), AU=np.stack([r[2] for r in recs]),
             PS=np.stack([r[3] for r in recs]), PA=np.stack([r[4] for r in recs]), CF=np.stack([r[5] for r in recs]),
             L=np.stack([r[6] for r in recs]), res=np.stack([r[7] for r in recs]), shutter=float(np.median(shut)))
    return a


def main():
    out, ref = sys.argv[1:3]
    arms = {}
    for spec in sys.argv[3:]:
        lab, path = spec.split('=', 1)
        a = load(path)
        Z, A, W, ok, step = rt.tile_fits(a)
        a.update(Zt=Z, At=A, Wt=W, ok=ok, step=step)
        arms[lab] = a
        print('%s: %d groups, positions %.0f..%.0f step %.1f, shutter %.3g s, valid tiles %d' % (lab, len(a['z']), a['z'].min(), a['z'].max(), step, a['shutter'], int(ok.sum())), flush=True)
    common = np.ones_like(arms[ref]['ok'])
    for a in arms.values():
        common &= a['ok']
    tiles = list(zip(*np.nonzero(common)))
    print('tiles valid in every arm:', len(tiles))
    if len(tiles) < 20:
        print('too few common tiles')
        return
    res = {'centres': rt.CENTRES.tolist(), 'tiles': len(tiles), 'arms': {}}
    for lab, a in arms.items():
        half = int(min(96, 6 * ((a['z'].max() - a['z'].min()) // 12)))
        bins, surf, cnt, noise = rt.pooled(a, a['Zt'][..., 1], tiles, half=half)
        rings = [rt.ring_fit(bins, surf[r], cnt) for r in range(surf.shape[0])]
        lev = float(np.median([np.median(a['L'][:, j, i]) for j, i in tiles]))
        a['rings'], a['level'] = rings, lev
        a['zB2'] = float(np.median([a['Zt'][j, i, 1] for j, i in tiles]))
        a['wB2'] = float(np.median([a['Wt'][j, i, 1] for j, i in tiles]))
        res['arms'][lab] = dict(rings=rings, level=lev, zB2=a['zB2'], wB2=a['wB2'], shutter=a['shutter'], noise=noise.tolist(),
                                surface=surf.tolist(), bins=bins.tolist())
        print('%s: level %.0f DN, B2 best focus %.1f, B2 width %.0f units' % (lab, lev, a['zB2'], a['wB2']))
    R = arms[ref]
    others = [l for l in arms if l != ref]
    print('--- per ring: signal power against %s at the groups\' own exposure -> per second of exposure; ring best focus against B2 (units); width' % ref)
    print('   f     ' + '   '.join('%-34s' % l for l in others) + '   %s z0 / W' % ref)
    for r in range(24):
        c = rt.CENTRES[r]
        if not 0.06 < c < 0.46:
            continue
        rr = R['rings'][r]
        row = '  %.2f  ' % c
        for l in others:
            a = arms[l]
            x = a['rings'][r]
            if x.get('A') and rr.get('A') and x['A'] > 0 and rr['A'] > 0 and x['rms'] < 0.2 * x['A'] and rr['rms'] < 0.2 * rr['A']:
                q = x['A'] / rr['A']
                t = q * (a['level'] / R['level']) * (R['shutter'] / a['shutter']) if a['shutter'] and R['shutter'] else float('nan')
                row += '%5.2f -> %5.2f   z0 %+6.1f  W %4.0f      ' % (q, t, x['z0'], x['W'])
            elif x.get('A') and x['A'] > 0 and x['rms'] < 0.2 * x['A']:
                row += '(%s has none)  z0 %+6.1f  W %4.0f      ' % (ref, x['z0'], x['W'])
            else:
                row += '      -                             '
        row += ('%+6.1f / %4.0f' % (rr['z0'], rr['W'])) if rr.get('A') else '   -'
        print(row)
    json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    main()
