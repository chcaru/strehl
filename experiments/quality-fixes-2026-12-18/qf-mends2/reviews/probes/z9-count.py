"""Opens the key of z8's pairs, sets the eye's answers beside z7's marks, and counts by the two kinds of disc."""
import json, pathlib, re; from collections import Counter
O = pathlib.Path('G:/strehl-work/qf-review-mends2/out/s'); T = pathlib.Path(__file__).parents[1] / 'scarab-pairs-answers.txt'; A = dict(re.findall(r'^(\d+) ([AB=])$', T.read_text('utf-8'), re.M)); K = json.load(open(O / 'pairs-key.json')); V = {v['q']: v for v in json.load(open(O / 'verdict.json'))}; rows = []
for n, k in K.items():
    v = V[k['q']]; a = A[n]; eye = 'alike' if a == '=' else 'nearer' if (a == 'A') == (k['A'] == 'final') else 'FARTHER'
    if k['kind'] != 'pair': print('check', n, k['kind'], v['x'], v['y'], 'the final is', eye); continue
    rows.append(dict(v, eye=eye, card=int(n)))
rows.sort(key=lambda r: (r['kind'] != 'MEND', r['kind'], r['q'])); 
for r in rows: print(f"{r['kind']:5} {r['x']},{r['y']} card {r['card']:2} | apart {r['apart']:4} shot {r['plane']} ring {r['ring']:4} kept {r['kept']:4} before {r['before']:4} share {r['share']:5} | {r['says']:7} {'' if r['judged'] else '(ring too poor)':15} | eye {r['eye']}")
for name, f in (('over a mend', lambda r: r['kind'] == 'MEND'), ('undoes the no-grid change', lambda r: r['kind'] != 'MEND')):
    z = [r for r in rows if f(r)]; j = [r for r in z if r['judged']]; print(name, len(z), '| measure, all', dict(Counter(r['says'] for r in z)), '| measure, judged', dict(Counter(r['says'] for r in j)), '| eye', dict(Counter(r['eye'] for r in z)), '| both', dict(Counter((r['says'], r['eye']) for r in z)))
    print('   farther by both:', [(r['x'], r['y']) for r in z if r['says'] == r['eye'] == 'FARTHER']); print('   they contradict:', [(r['x'], r['y'], r['says'], r['eye']) for r in z if {r['says'], r['eye']} == {'nearer', 'FARTHER'}])
json.dump(rows, open(O / 'rows-final.json', 'w'))
