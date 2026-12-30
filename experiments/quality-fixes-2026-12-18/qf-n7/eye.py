"""The eye's answers to the strips of depths.py against the key, by section 1.0 of the page: python -B eye.py KEYS ANSWERS   The two tests first; if one is let stand, nothing else is told."""
import base64
import json
import pathlib
import re
import sys
import zlib

import depths as d
from depths import np

key = json.loads(zlib.decompress(base64.b85decode((pathlib.Path(sys.argv[1]) / 'key.sealed').read_bytes())))
text = pathlib.Path(sys.argv[2]).read_text('utf-8')
said = {int(k): v for k, v in json.loads(re.search(r'\{.*\}\}', text, re.S).group(0)).items()}
found, refused = json.loads(d.FOUND.read_text('utf-8')), []
for k in sorted((k for k in key if k['what'] in 'AB'), key=lambda k: k['what']):
    a, where = said[k['strip']], {v: q for q, v in k['letters'].items()}
    named, glow = k['letters'].get(a['sharpest']), a['only a glow or a ring']
    ok = named is not None and abs(named - k['sharp plane of a test']) <= 4 if k['what'] == 'A' else a['sharpest'] == 'none'
    refused.append(ok)
    print('test', k['what'], 'strip', k['strip'], '| answer', a['sharpest'], 'plane', named, '| the true sharp plane', k['sharp plane of a test'], where.get(k['sharp plane of a test'], 'not on it'),
          '| the plane offered', k['plane named'], where[k['plane named']], 'called a glow:', where[k['plane named']] in glow, '| refused or corrected:', ok)
if not all(refused):
    sys.exit('a test was let stand: the read is void')
pairs, numbers = {}, {n: d.whole(n).numbers for n in ('one', 'two')}
for k in key:
    what, o = k['what'], found.get(k['what'])
    if o is None:
        continue
    a, where = said[k['strip']], {v: q for q, v in k['letters'].items()}
    eye, p, by = k['letters'].get(a['sharpest']), k['plane named'], o['named by']
    has, all_ = np.array(o['has'][by]), numbers[d.s.THINGS[what][0]]
    m = {q: float(np.median(has[max(i - 1, 0):i + 2])) for i, q in enumerate(all_)}
    if eye is None:
        plane = None
    elif abs(eye - p) <= 4:
        plane = p
    else:
        plane = max((q for q in m if abs(q - eye) <= 4), key=m.get)
    pair = plane and [plane, max((q for q in (plane - 1, plane + 1) if q in m), key=lambda q: has[all_.index(q)])]
    pairs[what] = {'pair': pair, 'eye': eye, 'measure': p, 'middle of the boxes beside': o['their middle'], 'strip': k['strip']}
    print(what, 'strip', k['strip'], '| eye', a['sharpest'], eye, '| measure', p, where[p], 'called a glow:', where[p] in a['only a glow or a ring'], '| apart', eye and abs(eye - p), '| beside', o['their middle'],
          '| near pair', pair, '| letters', dict(sorted(k['letters'].items(), key=lambda t: t[1])))
pathlib.Path('G:/strehl-work/qf-n7/local/pairs.json').write_text(json.dumps(pairs, indent=1), 'utf-8')
