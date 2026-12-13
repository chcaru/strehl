"""Lane hold-picture: the three crop places, chosen by rule from tiles.json before any furnace-over-held ratio is read.

  python places.py <out.json>

The rules use only what tiles.json holds (computed in hp.py select on the mean of all six renders; shared detail is the
cross power of the furnace halves' mean with the held halves' mean, favouring neither stack) and the mean of the two
full renders' luma at each tile (for the edge test):

- fine: the subject tile with the most shared detail in B2 (0.15-0.30 cycles/px, over level squared);
- edge: among subject tiles in the top tenth of shared B1 detail (0.06-0.15), the one whose luma has the most
  coherent single orientation (structure tensor coherence over the tile): an edge or a hair;
- dark: among subject tiles that are both dark (darkest third) and smooth (lowest third of shared detail), the one
  whose level is the median of that set.
Crops are 384 px squares centred on the tile's centre, in H's grid.
"""
import json
import pathlib
import sys

import numpy as np

import hp


def coherence(l):
    gy, gx = np.gradient(l.astype(np.float64))
    jxx, jyy, jxy = (gx * gx).sum(), (gy * gy).sum(), (gx * gy).sum()
    tr = jxx + jyy
    return float(np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / tr) if tr > 0 else 0.0


def main(out):
    sel = json.loads((hp.TIL / 'tiles.json').read_text())
    tiles = [r for r in sel['tiles'] if r['subject'] or r['ground']]
    subj = [i for i, r in enumerate(tiles) if r['subject']]
    tex = np.array([r['texture'] for r in tiles])
    tex1 = np.array([r['texture_b1'] for r in tiles])
    lvl = np.array([r['level'] for r in tiles])
    places = {}
    places['fine'] = int(max(subj, key=lambda i: tex[i]))
    top1 = [i for i in subj if tex1[i] >= np.percentile(tex1[subj], 90) and i != places['fine']]
    a = np.load(hp.TIL / 'F.npy', mmap_mode='r')
    b = np.load(hp.TIL / 'H.npy', mmap_mode='r')
    coh = {i: coherence(0.5 * (np.asarray(a[i]).mean(2) + np.asarray(b[i]).mean(2))) for i in top1}
    places['edge'] = int(max(top1, key=lambda i: coh[i]))
    ds = [i for i in subj if tiles[i]['dark'] and tiles[i]['smooth']]
    ds.sort(key=lambda i: lvl[i])
    places['dark'] = int(ds[len(ds) // 2])
    res = {}
    for k, i in places.items():
        t = tiles[i]
        res[k] = dict(index=i, tile_yx=[t['y'], t['x']], centre_yx=[t['y'] + hp.T // 2, t['x'] + hp.T // 2],
                      level=t['level'], texture_b2=t['texture'], texture_b1=t['texture_b1'],
                      coherence=coh.get(i), size=384)
        print(k, res[k])
    res['rule_sets'] = dict(edge_candidates=len(top1), dark_smooth_candidates=len(ds))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
