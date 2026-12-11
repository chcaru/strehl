"""Lane pair: the places for the native crops, chosen by rule from the per-tile measures (printed and saved).

  python places.py <out.json> <A1> <A2> <B1> <B2>

- head: the in-span tile with the most shared detail (texture), where both arms are at their best;
- B worst: the in-span tile where B's pooled amplitude (ring 0.15-0.25, sum over channels) is lowest against A's;
- A worst: the in-span tile where A's amplitude is lowest against B's (B's amplitude highest);
- far: the in-span tile farthest from the coarse arm's nearest plane (d from the fine arm's through-focus peak);
- dark: the darkest subject tile that is not ground (level rank 5 %), for noise;
- smooth: the smooth tile with the highest level (defocused body), for noise.
"""
import json
import pathlib
import sys

import numpy as np

import masters as ms


def main(out, a1, a2, b1, b2):
    sel = json.loads((ms.TIL / 'tiles.json').read_text())
    tiles = sel['tiles']
    dep = {(t['y'], t['x']): t for t in json.loads((ms.SCR / 'depth-default.json').read_text())['tiles']}
    NA, CA, _, _ = ms.pair_terms(a1, a2)
    NB, CB, _, _ = ms.pair_terms(b1, b2)
    ca, cb = ms.chsum(CA)[:, 1], ms.chsum(CB)[:, 1]
    span = np.array([t['in_span'] for t in tiles])
    lvl = np.array([t['level'] for t in tiles])
    tex = np.array([t['texture'] for t in tiles])
    smooth = np.array([t['smooth'] for t in tiles])
    with np.errstate(all='ignore'):
        amp = np.where((ca > 0) & (cb > 0), np.sqrt(cb / ca), np.nan)
    idx = np.nonzero(span & np.isfinite(amp))[0]
    d = np.array([dep.get((t['y'], t['x']), {}).get('d_coarse', np.nan) for t in tiles])
    places = {}
    places['head'] = int(idx[np.argmax(tex[idx])])
    places['b_worst'] = int(idx[np.nanargmin(amp[idx])])
    places['a_worst'] = int(idx[np.nanargmax(amp[idx])])
    places['far'] = int(idx[np.nanargmax(d[idx])])
    order = np.argsort(lvl)
    places['dark'] = int(order[int(0.05 * len(order))])
    sm = np.nonzero(smooth)[0]
    places['smooth'] = int(sm[np.argmax(lvl[sm])])
    res = {}
    for k, i in places.items():
        t = tiles[i]
        res[k] = dict(tile_yx=[t['y'], t['x']], centre_yx=[t['y'] + ms.T // 2, t['x'] + ms.T // 2], level=t['level'],
                      amp_ring2=None if not np.isfinite(amp[i]) else float(amp[i]), d_coarse=None if not np.isfinite(d[i]) else float(d[i]))
        print(k, res[k])
    pathlib.Path(out).write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:6])
