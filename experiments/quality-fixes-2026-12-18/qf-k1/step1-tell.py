"""Part 4, step 1: the kept figures of the run, place by place. Told, after the word; nothing is judged here.

    python -B step1-tell.py beetle"""
import sys

import fall as A
import json

t = json.loads((A.OUT / f'step1-{sys.argv[1]}.json').read_text('utf-8'))
print('the word:', t['word'])
short = {'far planes out': 'over 8', 'far planes out, far as over 3': 'over 3', 'far planes out, far as over 16': 'over 16', 'near planes out': 'near out', 'far out round a wrong depth': 'wrong depth', "the average off, the engine's own weights": 'average off'}
print('green of the sum in 1/100 of what was missing that comes back: 0 as today, 100 the pair; * by the bars it comes back')
for p in t['places']:
    lost = p['missing'][1]
    a = p['account']
    print(p['role'], p['x'], p['y'], p['sort'] or '', 'px', p['px'], 'plane', p['first'], 'pair', [round(v, 1) for v in p['pair']], 'today', [round(v, 1) for v in p['today']])
    if p['role'] == 'quiet':
        print('    moved by, and the sum, red green blue', {s: (p['arms'][n]['moved by'], [round(v, 1) for v in p['arms'][n]['sum']]) for n, s in short.items() if n in p['arms'] and p['arms'][n]['moved by'] > .01})
        continue
    print('   ', {s: str(round(100 * (p['arms'][n]['sum'][1] - p['today'][1]) / lost)) + '*' * p['arms'][n]['comes back'] for n, s in short.items()}, '; at 2 and 4, 8 to 64, 128 up', [round(100 * (p['arms'][f'far planes out at {c}']['sum'][1] - p['today'][1]) / lost) for c in ('2 and 4 px', '8 to 64 px', '128 px and up')])
    print('    far planes hold', a['far planes'], 'of', a['missing green, mean'], '; by size', a['by size'], '; planes that keep most away', a['the six planes that keep most away'], '; brightest near', p['bright'])
    print('    evidence, greatest (plane), pair; the far share without the rule and with it', {s: (r['greatest evidence'], r['its plane'], r['the pair has'], r['far, share without the rule'], r['with it']) for s, r in p['the rule'].items()})
A.peak()
