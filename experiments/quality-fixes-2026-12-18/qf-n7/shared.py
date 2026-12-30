"""Line 3e, told after its count for the record; no bar is here, `count.py many` has them all.

    WALK=walk-lots python -B shared.py KEYS ANSWERS-1 ANSWERS-2 PLACES        shared.json is written beside this file

Every thing that both hands name: its address, the share of px round it whose sharpest plane lies within 6 of the pair, how far it lies from a glint, from what a fill, a mend or a disc has touched, and from each of
the five; and the kinds by hand. Thought of after the count, so it decides nothing."""
import json
import pathlib
import sys

from count import key_of, many_one, said_in, same_spots
import lots as q
import rests


def main(keys, first, second, places):
    keys = [key_of(keys, h) for h in (1, 2)]
    saids = [{k['what']: said[k['card']] for k in key} for key, said in ((k, said_in(p, k)) for k, p in zip(keys, (first, second)))]
    at = json.loads(pathlib.Path(places).read_text('utf-8'))
    kind = {k['what']: k for k in keys[0]}
    five = {n: ((a + b) / 2 - q.X, (c + e) / 2 - q.Y) for n, (_, a, b, c, e) in q.THINGS.items()}
    out = []
    for n in [f'square {k}' for k in range(12)]:
        p = at['places'][int(n.split()[1])]
        g, (x0, y0) = q.grounds[p['window']], q.grounds[p['window']]['corner']
        for i, j in same_spots(saids[0][n], saids[1][n]):
            a, b = saids[0][n][i], saids[1][n][j]
            x, y = (int(round(p['at'][r] - 60 + 6 * (float(a[c]) + float(b[c])))) for r, c in ((0, 'x'), (1, 'y')))
            of = lambda name: round(float(g[name][y - y0, x - x0]))
            near = min(five, key=lambda f: max(abs(x - five[f][0]), abs(y - five[f][1])))
            out.append({'square': int(n.split()[1]), 'window': p['window'], 'file px': [x + q.X, y + q.Y], 'hand 1': f"{a['like']}, {a['seen']}: {a['what']}", 'hand 2': f"{b['like']}, {b['seen']}: {b['what']}",
                        'share sharp there, hand 1 and 2': [kind[n]['sharp'][min(int(float(v['y'])), 9)][min(int(float(v['x'])), 9)] for v in (a, b)], 'px from a glint': of('glint'), 'px from a fill, mend or disc': of('busy'),
                        'px from the nearest of the five': [near, round(max(abs(x - five[near][0]), abs(y - five[near][1])))]})
            print(out[-1], flush=True)
    kinds = {f'hand {h}': {name: {w: sum(a['like'] == w for n, k in kind.items() if k['kind'] == name for a in said[n]) for w in ('olive', 'line', 'stain', 'smooth', 'block', 'else')} for name in ('square', 'nothing', 'planted')} for h, said in enumerate(saids, 1)}
    alone = {f'hand {h}': {n: [f"{a['like']}, {a['is']}, {a['seen']}: {a['what']}" for a in said[n]] for n, k in kind.items() if k['kind'] == 'nothing' and said[n]} for h, said in enumerate(saids, 1)}
    print(kinds, alone)
    print('squares that hold one of the five', {k: [n for n, (x, y) in five.items() if max(abs(x - p['at'][0]), abs(y - p['at'][1])) < 60] for k, p in enumerate(at['places'][:12]) if any(max(abs(x - p['at'][0]), abs(y - p['at'][1])) < 60 for x, y in five.values())})
    got = {'the count': many_one(keys[0], saids)[0], 'the lot': at['told'], 'the squares, middle in file px': [[p['window'], p['at'][0] + q.X, p['at'][1] + q.Y, p['pair']] for p in at['places'][:12]], 'kinds named, by hand': kinds, 'named on the nothing-cards': alone, 'what both name': out}
    (pathlib.Path(__file__).parent / 'shared.json').write_text(rests.lines(json.dumps(got, indent=1, ensure_ascii=False)) + '\n', 'utf-8', newline='\n')


main(*sys.argv[1:])
