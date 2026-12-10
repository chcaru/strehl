"""Optics lane, part 3: compare apertures on tonight's dense through-focus stacks (the scarab).

  python dense_analyse.py <out.json> <tile 64|256> <reference label> <label>=<tag folder> [...]

<tag folder> holds the chunks of one stack (c1, c2, ...), each a dense_reduce.py output. The
method is r1_transfer.py's, on the chosen tile size and without a tile class:

  * per tile, the B2 (0.15-0.30) through-focus curve is fitted (Gaussian + constant); tiles whose
    peak is at least two planes inside the sweep and above 8x noise in EVERY arm are used;
  * each tile's sweep is shifted to its own B2 best focus, the tiles are pooled in 6-unit bins and
    each 0.02 ring's pooled curve is fitted: peak A, centre z0 against B2, width W;
  * per ring against the reference arm: peak ratio (what a fold that elects one plane gets), area
    ratio A W (what a fold that could use every plane would get; also the quantity a tile that
    spans depth still measures), and the peak ratio per second of capture (the measured time from plane to plane of
    each stack; 4T + 4.35 s if the stamps are missing).

The object cancels in the ratios only if it fills the pupil alike at every aperture; a specular
subject does not (optics.md 1.9), so these are the ratios the PICTURE gets on this subject, not
the lens's transfer. On 256-px tiles the curve is the surface's slope (about 330 units a tile),
so only the area ratio means anything there.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r1_transfer as rt  # noqa: E402

OVERHEAD = 4.35


def load(folder, n):
    recs, shut, gaps = [], [], []
    for d in sorted(pathlib.Path(folder).glob('c*')):
        G = json.load(open(d / 'groups.json'))
        at = [g.get('at') for g in G]
        if all(v is not None for v in at):
            gaps += list(np.diff(np.array(at, float)) / 1000.0)
        for i, g in enumerate(G):
            f = d / ('%04d.npz' % i)
            if not f.exists():
                continue
            z = np.load(f)
            p = 'p%d_' % n
            recs.append((float(g['target'] if g.get('target') is not None else g['focus'][0]), z[p + 'cross'], z[p + 'auto'],
                         z[p + 'prof_cross'], z[p + 'prof_auto'], z['clip%d' % n], z[p + 'level'], z['res_global']))
            shut.append(float(g.get('shutter') or 0))
    order = np.argsort([r[0] for r in recs])
    recs = [recs[i] for i in order]
    return dict(z=np.array([r[0] for r in recs]), S=np.stack([r[1] for r in recs]), AU=np.stack([r[2] for r in recs]),
                PS=np.stack([r[3] for r in recs]), PA=np.stack([r[4] for r in recs]), CF=np.stack([r[5] for r in recs]),
                L=np.stack([r[6] for r in recs]), res=np.stack([r[7] for r in recs]), shutter=float(np.median(shut)),
                gap=float(np.median(gaps)) if gaps else float('nan'))


def main():
    out, n, ref = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    arms = {}
    for spec in sys.argv[4:]:
        lab, path = spec.split('=', 1)
        a = load(path, n)
        Z, A, W, ok, step = rt.tile_fits(a)
        a.update(Zt=Z, At=A, Wt=W, ok=ok, step=step)
        arms[lab] = a
        print('%s: %d groups, positions %.0f..%.0f, median step %.0f, shutter %.3g s, tiles with a valid B2 peak %d of %d' % (
            lab, len(a['z']), a['z'].min(), a['z'].max(), step, a['shutter'], int(ok.sum()), ok.size), flush=True)
    common = np.ones_like(arms[ref]['ok'])
    for a in arms.values():
        common &= a['ok']
    tiles = list(zip(*np.nonzero(common)))
    print('tiles valid in every arm:', len(tiles))
    if len(tiles) < 30:
        print('too few common tiles')
        return
    res = {'centres': rt.CENTRES.tolist(), 'tiles': len(tiles), 'tile': n, 'arms': {}}
    half = 240 if n == 64 else 480
    for lab, a in arms.items():
        bins, surf, cnt, noise = rt.pooled(a, a['Zt'][..., 1], tiles, half=half)
        rings = [rt.ring_fit(bins, surf[r], cnt) for r in range(surf.shape[0])]
        a['rings'] = rings
        a['level'] = float(np.median([np.median(a['L'][:, j, i]) for j, i in tiles]))
        a['zB2'] = float(np.median([a['Zt'][j, i, 1] for j, i in tiles]))
        a['wB2'] = float(np.median([a['Wt'][j, i, 1] for j, i in tiles]))
        a['plane'] = a['gap'] if np.isfinite(a['gap']) else 4 * a['shutter'] + OVERHEAD  # the MEASURED time from plane to plane
        res['arms'][lab] = dict(rings=rings, level=a['level'], zB2=a['zB2'], wB2=a['wB2'], shutter=a['shutter'], plane=a['plane'], noise=noise.tolist(),
                                surface=surf.tolist(), bins=bins.tolist(), count=cnt.tolist())
        print('%s: level %.0f DN, median B2 best focus %.0f, median tile B2 width %.0f units, plane time %.2f s' % (lab, a['level'], a['zB2'], a['wB2'], a['plane']))
    R = arms[ref]
    others = [l for l in arms if l != ref]
    ok = lambda x: bool(x.get('A')) and x['A'] > 0 and x['rms'] < 0.15 * x['A'] and 20 < x['W'] < 2 * half * 0.9
    print('--- per ring against %s: peak ratio, area ratio (A W), peak ratio per capture second; ring best focus against B2 and width' % ref)
    print('   f     ' + '   '.join('%-46s' % l for l in others) + '   %s z0 / W' % ref)
    for r in range(24):
        c = rt.CENTRES[r]
        if not 0.06 < c < 0.48:
            continue
        rr = R['rings'][r]
        row = '  %.2f  ' % c
        for l in others:
            a = arms[l]
            x = a['rings'][r]
            if ok(x) and ok(rr):
                q = x['A'] / rr['A']
                lev = a['level'] / R['level']
                row += 'peak %5.2f area %5.2f /s %5.2f  z0 %+6.1f W %4.0f    ' % (q, q * x['W'] / rr['W'], q * lev * R['plane'] / a['plane'], x['z0'], x['W'])
            elif ok(x):
                row += '(%s has none)          z0 %+6.1f W %4.0f        ' % (ref, x['z0'], x['W'])
            else:
                row += '      -                                         '
        row += ('%+6.1f / %4.0f' % (rr['z0'], rr['W'])) if ok(rr) else '   -'
        print(row)
    json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    main()
