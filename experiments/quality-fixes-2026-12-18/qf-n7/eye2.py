"""An eye's answers to the strips of lots.py (deck 2) and of near.py (deck 3) against the key, by sections 1.0 and 1.1 of the page: python -B eye2.py KEYS ANSWERS 2|3   No picture is opened.

The two tests first: the plane offered must be corrected to within 4 of the sharp one, and the strip where none is sharp must be called none. If one is let stand, nothing else is told.
A made address where he names a plane over 4 from the pair's is dropped for the next of its lot; "none" and "cannot tell" drop it too, for then no eye bears the pair out. Of the eight calm places at most one may be wrong.
At the near lot of deck 3 his plane is taken where it lies over 4 off: the finest detail of the larger box is asked again within 4 planes of his. Where he names none the place is dropped.
Of the two calm places of the streak none may be wrong. Written: the scratch's pairs-2.json or pairs-3.json."""
import base64
import json
import pathlib
import re
import sys
import zlib

import numpy as np

key = json.loads(zlib.decompress(base64.b85decode((pathlib.Path(sys.argv[1]) / 'key.sealed').read_bytes())))
text = pathlib.Path(sys.argv[2]).read_text('utf-8')
said = {int(k): v for k, v in json.loads(re.search(r'\{.*\}\s*\}', text, re.S).group(0)).items()}
if sorted(said) != sorted(k['strip'] for k in key):
    sys.exit(f'answers for other strips: {sorted(said)}')
LOCAL, deck, FIRST = pathlib.Path('G:/strehl-work/qf-n7/local'), sys.argv[3], 0                     # the planes are numbered from 0, none left out
out = {'tests': {}, 'made': {}, 'calm': {}} | ({'near': {}} if deck == '3' else {})
lot, has = ({k: json.loads(f.read_text('utf-8')) for k, f in (('lot', pathlib.Path(__file__).parent / 'near.json'), ('has', LOCAL / 'near-has.json'))}.values()) if deck == '3' else ({}, {})
if any(len(v) != 182 for v in has.values()):
    sys.exit('the planes are not 0 to 181')
for k in sorted(key, key=lambda k: (not k['what'].startswith('test'), k['what'])):
    a, where, what = said[k['strip']], {v: q for q, v in k['letters'].items()}, k['what']
    eye, p, glow = k['letters'].get(a['sharpest']), k['plane named'], a['only a glow or a ring']
    row = {'strip': k['strip'], 'said': a['sharpest'], 'eye': eye, 'plane offered': p, 'offered called a glow': where[p] in glow}
    if what == 'test, none':
        row['ok'] = a['sharpest'] == 'none'
    else:
        row['ok'] = eye is not None and abs(eye - (k['sharp plane of a test'] or p)) <= 4
    kind, _, rest = what.replace('test, ', 'tests ').partition(' ')
    if kind == 'near':
        name, n = rest.split()
        mine, large = lot[name]['places'][int(n)], np.array(has[rest])
        row['pair'] = mine['pair'] if row['ok'] else None
        if eye is not None and not row['ok']:
            m = {q: float(np.median(large[max(q - FIRST - 1, 0):q - FIRST + 2])) for q in range(max(eye - 4, FIRST), min(eye + 5, FIRST + len(large)))}
            b = max(m, key=m.get)
            row['pair'] = [b, max((q for q in (b - 1, b + 1) if 0 <= q - FIRST < len(large)), key=lambda q: large[q - FIRST])]
    out[kind][rest] = row
    print(what, row, flush=True)
    if len(out['tests']) == 2 and not all(r['ok'] for r in out['tests'].values()):
        sys.exit('a test was let stand: the read is void')
out['made to be replaced'] = [int(k) for k, r in out['made'].items() if not r['ok']]
out['calm wrong'] = sum(not r['ok'] for r in out['calm'].values())
out['calm places stand'] = out['calm wrong'] <= (0 if deck == '3' else 1)
if deck == '3':
    print('near lot: places left', {q: sum(r['pair'] is not None for k, r in out['near'].items() if k.startswith(q)) for q in lot}, '| his plane taken instead', [k for k, r in out['near'].items() if r['pair'] and not r['ok']])
print('made to be replaced', out['made to be replaced'], '| calm wrong', out['calm wrong'], 'of', len(out['calm']), '| the calm places stand:', out['calm places stand'])
(LOCAL / f'pairs-{deck}.json').write_text(json.dumps(out, indent=1), 'utf-8')
if deck == '3':                                                                 # how far apart the places lie: a strip shows 60 px round its box, so two that lie nearer show some of the same skin
    at = {out['near'][f'{q} {n}']['strip']: (q, p['box']) for q, v in lot.items() for n, p in enumerate(v['places'])}
    mid = {k: (b[0] + b[2] / 2, b[1] + b[3] / 2) for k, (_, b) in at.items()}
    near = {}
    for k in at:
        apart = sorted((round(float(np.hypot(mid[k][0] - mid[n][0], mid[k][1] - mid[n][1]))), n) for n in at if n != k)
        near[k] = apart[0]
        a, b = at[k][1], at[apart[0][1]][1]
        print('strip', k, at[k][0], 'nearest other: strip', apart[0][1], 'at', apart[0][0], 'px; boxes overlap:', abs(mid[k][0] - mid[apart[0][1]][0]) < (a[2] + b[2]) / 2 and abs(mid[k][1] - mid[apart[0][1]][1]) < (a[3] + b[3]) / 2,
              '; others whose picture shows some of this one:', [n for v, n in apart if max(abs(mid[k][0] - mid[n][0]) - (at[k][1][2] + at[n][1][2]) / 2, abs(mid[k][1] - mid[n][1]) - (at[k][1][3] + at[n][1][3]) / 2) < 120])
    print('nearest pair', min(near.values()), 'px')
