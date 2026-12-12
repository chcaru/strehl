"""Lane restore-bright: the three places for the owner's crops, chosen by rule before any switch-on render is looked at.

  python places_rb.py <out.json>

- detail: the pair's `head` place (pair/results/places.json): the in-span tile with the most shared detail;
- dark: the pair's `dark` place: a dark subject tile (level rank 5 %);
- glints: the textured subject tile (tiles.json `lit_texture`) with the most pixels over the display white
  (0.12 in linear 1 s units, the crops' WHITE) in the 1 s arm's render B5 as shipped. Read from B5 only.
Centres are in B5's pixel grid (the pair's reference).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-bright')
PAIR = pathlib.Path('C:/strehl-scratch/impl/wt/restore-bright/experiments/frontier-impl-2026-12-10/pair/results')
T = 256
WHITE = 0.12


def main(out):
    pp = json.loads((PAIR / 'places.json').read_text())
    tiles = json.loads((SCR / 'tiles' / 'tiles.json').read_text())['tiles']
    m = tifffile.imread(str(SCR / 'out' / 'B5' / 'master.tiff'), maxworkers=4)[..., :3].astype(np.float32)
    lum = m.mean(2)
    best = None
    dy, dx = pp['head']['centre_yx']
    for t in tiles:
        if not t['lit_texture']:
            continue
        # Amended before any switch-on render existed: the first run of this rule chose the detail place's own tile;
        # a glints place must not overlap the detail crop (centres at least one crop, 384 px, apart on an axis).
        if abs(t['y'] + T // 2 - dy) < 384 and abs(t['x'] + T // 2 - dx) < 384:
            continue
        n = int((lum[t['y']:t['y'] + T, t['x']:t['x'] + T] > WHITE).sum())
        if best is None or n > best[0]:
            best = (n, t)
    n, t = best
    res = dict(
        detail=dict(centre_yx=pp['head']['centre_yx'], rule='pair head: in-span tile with most shared detail'),
        dark=dict(centre_yx=pp['dark']['centre_yx'], rule='pair dark: subject tile at level rank 5 %'),
        glints=dict(centre_yx=[t['y'] + T // 2, t['x'] + T // 2], rule='textured tile with most B5 pixels over '
                    'display white 0.12', count_over_white=n, tile_yx=[t['y'], t['x']]),
    )
    print(json.dumps(res, indent=1))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
