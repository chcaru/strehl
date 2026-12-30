"""What the two readers of line 1.2 said, told for the record: no bar is here, `count.py see` has them all.

    python -B told.py KEYS ANSWERS-1 ANSWERS-2          told.json is written beside this file

For each square: what each reader named, how far from the box, and whether it is in the right sense. And two figures thought of AFTER the count, which decide nothing: `by chance` holds two readers for independent, but both
look at the same true differences. So `agreed`: the box of a thing is laid at every place of the calm squares where a thing may lie, 15 to 40 px off the middle, and it is asked how often both readers would have named it
there, within 12 px and in the right sense, by what they really wrote."""
import itertools
import json
import pathlib
import sys

from count import FIVE, SENSE, key_of, reach, said_in


def main(keys, *answers):
    keys = [key_of(keys, h) for h in (1, 2)]
    saids = [{k['what']: said[k['card']] for k in key} for key, said in ((k, said_in(p, k)) for k, p in zip(keys, answers))]
    key = {k['what']: k for k in keys[0]}
    calm, out = [n for n in key if key[n]['kind'] == 'calm'], {}
    for n, k in sorted(key.items(), key=lambda i: (i[1]['kind'] != 'five', i[1]['kind'], i[0])):
        out[n] = {'kind': k['kind']} | {f'hand {h}': [f"{a['is']}, {a['seen']}, " + (f"{reach(a, k['box']):.0f} px off the box" if k['kind'] != 'calm' else f"at {12 * a['x']:.0f},{12 * a['y']:.0f}") + f": {a['what']}" for a in said[n]] for h, said in enumerate(saids, 1)}
    figures = {}
    for n in FIVE:
        w, h = key[n]['box'][2:]
        at = [(x, y) for x, y in itertools.product(range(120), range(120)) if 15 <= ((x - 60) ** 2 + (y - 60) ** 2) ** .5 <= 40]
        hits = [[any(reach(a, (x - w // 2, y - h // 2, w, h)) <= 12 and a['is'] in SENSE[n] for a in said[c]) for said in saids] for c in calm for x, y in at]
        figures[n] = {'named on its card, hand 1 and 2': [len(s[n]) for s in saids], 'agreed on calm squares, in 100': round(100 * sum(map(all, hits)) / len(hits), 1), 'one of two there, in 100': round(100 * sum(map(any, hits)) / len(hits), 1)}
    (pathlib.Path(__file__).parent / 'told.json').write_text(json.dumps({'the five': figures, 'the squares': out}, indent=1, ensure_ascii=False) + '\n', 'utf-8', newline='\n')
    print(json.dumps(figures, indent=1))
    for n in (*FIVE, *calm):
        print(n, json.dumps(out[n], indent=1, ensure_ascii=False))


main(*sys.argv[1:])
