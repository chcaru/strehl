"""Two plain facts for line 3f and 4f.

    WALK=walk-lots python -B other.py depths TO     over all 24 squares of the lot of 3e, 25 places in each: where do BOTH boxes name a depth that the square's own pair is not of; and what the px map said there
    WALK=walk-lots python -B other.py slab TO       the slab at 2317,2384 of the file in every state of the light, through the look; TO/slab.png for the author

Written: other.json."""
import json
import sys

import cards as k_
import depth
import steps as s
from lots import W, X, Y, cv2, np
from steps import grid, lay, lights, mends, shown, square, through


def depths(to):
    squares, some = json.loads((W.pathlib.Path(to) / 'many.json').read_text('utf-8'))['places'], []
    for k, p in enumerate(squares):
        for v in range(12, 109, 24):
            for u in range(12, 109, 24):
                some.append(dict(square=k, window=p['window'], at=[p['at'][0] - 60 + u, p['at'][1] - 60 + v], pair=p['pair'], sharp=p['sharp'][depth.tenth(v)][depth.tenth(u)]))
    depth.heard(some)
    off = lambda p, b: abs(p[b] - p['pair'][0]) > 8
    agree = [p for p in some if abs(p['small box'] - p['larger box']) <= 5]
    out = {'places': len(some), 'both boxes agree within 5': len(agree), 'of these over 8 from the own pair': [[p['square'], *p['at'], p['small box'], p['larger box'], p['pair'][0], p['sharp']] for p in agree if off(p, 'small box') and off(p, 'larger box')],
           'larger box over 8 from the own pair': sum(off(p, 'larger box') for p in some), 'small box over 8 from it': sum(off(p, 'small box') for p in some),
           'share sharp by the px map under .5': sum(p['sharp'] < .5 for p in some), 'of these both boxes name the own pair within 8': sum(p['sharp'] < .5 and not off(p, 'small box') and not off(p, 'larger box') for p in some)}
    return {'depths': out}


def slab(to):
    x, y = 2317 - X, 2384 - Y
    box, c = (x - 24, y - 24, 48, 48), square((x - 24, y - 24, 48, 48))
    L = lights('two', box, (112, 113))
    v = {n: np.float32(through(L[n], box)) / 257 for n in ('near', 'bare', 'restored', 'no grid', 'filled', 'mends')} | {'file': np.float32(shown(box)) / 257}
    out, names = {}, list(v)
    for a, b in zip(names[1:], names[2:]):
        d = np.abs(v[a] - v[b]).max(-1)
        out[f'{a} to {b}'] = {'px of 3,600 that differ by over half a step': int((d > .5).sum()), 'by over 10': int((d > 10).sum()), 'most, steps after the look': round(float(d.max()), 1)}
    own = {n: W.pathlib.Path(n) and [int(i) for i in np.argwhere(np.abs(L[n] - L[m]).max(-1)[s.OFF - 6:-s.OFF + 6, s.OFF - 6:-s.OFF + 6] > 0).min(0)[::-1]] + [int(i) for i in np.argwhere(np.abs(L[n] - L[m]).max(-1)[s.OFF - 6:-s.OFF + 6, s.OFF - 6:-s.OFF + 6] > 0).max(0)[::-1]]
           if (np.abs(L[n] - L[m]).max(-1)[s.OFF - 6:-s.OFF + 6, s.OFF - 6:-s.OFF + 6] > 0).any() else None for m, n in (('restored', 'no grid'), ('no grid', 'filled'), ('filled', 'mends'))}
    out['px of the square that each of them touches, x0 y0 x1 y1'] = own
    out['the straight side'] = {}
    for n in names:                                                             # the column where the step to the next is greatest and stands over the most rows
        g = np.abs(np.diff(v[n].mean(-1), axis=1))
        rows = (g > 12).sum(0)
        j = int(rows.argmax())
        q = 26 + int(rows[26:41].argmax())
        run = lambda w: max((len(t) for t in ''.join('x' if o else ' ' for o in w).split()), default=0)
        out['the straight side'][n] = {'the most rows with a step over 12, columns 26 to 40, where the slab ends': int(rows[q]), 'column': q, 'the longest run of rows there': run(g[:, q] > 12), 'columns 26 to 40': [int(r) for r in rows[26:41]], 'mean step of rows 14 to 40 there': [round(float(t), 1) for t in np.diff(v[n].mean(-1), axis=1)[14:41, 26:41].mean(0)]}
    cells = [k_.cell(np.uint8(np.clip(q, 0, 255)), (0, 0, 60, 60), 60, n) for n, q in v.items()]
    cv2.imwrite(str(W.pathlib.Path(to) / 'slab.png'), k_.page(cells, 4, 2)[..., ::-1])
    return {'slab': out}


OUT = W.HERE / 'other.json'
kept = json.loads(OUT.read_text('utf-8')) if OUT.exists() else {}
got = {'depths': depths, 'slab': slab}[sys.argv[1]](sys.argv[2])
print(json.dumps(got, indent=1))
OUT.write_text(depth.rests.lines(json.dumps(kept | got, indent=1)) + '\n', 'utf-8', newline='\n')
