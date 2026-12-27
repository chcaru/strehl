# 1 and 7: what a deck tells before it is read, and what its record holds
import json, os, re, shutil, struct, pathlib, zlib
import numpy as np, cv2
from bench import judge
from bench import judge as _j
import bench.judge as J, sys
J = sys.modules['bench.judge']
R = pathlib.Path('G:/strehl-work/tb-review-judge')
A = pathlib.Path('G:/strehl-work/tb-judge')
decks = [A/'reader/out/deck', A/'reader-2/out/deck']
for d in decks:
    note = json.loads((d/'deck.json').read_text()); print(d.parent.parent.name, note)
    key, cuts = J._get_key(d/'key.sealed', note['mark'])
    rows = {q['n']: q for q in key['rows'] if q['n'] is not None}
    # PNG chunks
    kinds, sizes = set(), {}
    for n in rows:
        b = (d/f'card-{n:02}.png').read_bytes(); at = 8
        while at < len(b):
            L, k = struct.unpack('>I4s', b[at:at+8]); kinds.add(k); at += 12+L
        sizes[n] = len(b)
    print('png chunks', kinds)
    page = (d/'page.html').read_text('utf-8')
    bare = re.sub(r'data:image/jpeg;base64,[A-Za-z0-9+/=]+', '', page)
    print('page without pictures', len(bare), 'names on it', [n for n in key['names'] if n in bare], 'title', re.findall(r'<title>.*?</title>', bare), 'kinds', [k for k in ('largest','by lot','twin','blurred','planted','again','flat dark') if k in bare])
    print(re.findall(r'(?:"|\')[^"\']*single shot[^"\']*(?:"|\')', bare)[:3])
    # mtimes order vs file order; order of the kinds along the cards
    t = [os.stat(d/f'card-{n:02}.png').st_mtime_ns for n in sorted(rows)]
    print('mtimes in card order', t == sorted(t))
    print('kinds in card order', ''.join({'': q['kind'][0], 'twin': 'T', 'blurred': 'B', 'planted': 'P', 'again': 'R'}[q['check']] for _, q in sorted(rows.items())))
    print('new as A:', sum(q['a']==1 for q in rows.values() if not q['check']), 'of', sum(not q['check'] for q in rows.values()))
    print('false side', [q['false'] for q in rows.values() if q['check'] in J.FALSE])
    # does the page say "No shot" etc. alike
    rec = (d/'record.json').read_text('utf-8')
    print('record keys', list(json.loads(rec)['key']), 'paths', re.findall(r'[A-Z]:[\\/][^"]{0,30}', rec))
# folder names: read in code, count only
names = set()
def grab(o):
    if isinstance(o, dict): [grab(v) for v in o.values()]
    elif isinstance(o, list): [grab(v) for v in o]
    elif isinstance(o, str) and re.search(r'[\\/]', o):
        names.update(p for p in re.split(r'[\\/]+', o) if len(p) > 4)
for f in pathlib.Path('G:/strehl-work/qf-pitcard/whole').glob('*/run.json'):
    try: grab(json.loads(f.read_text('utf-8')))
    except Exception as e: print('unread', f.parent.name, type(e).__name__)
for w in pathlib.Path('G:/strehl-work/tb3-window/store3').glob('*/window.json'):
    grab(json.loads(w.read_text('utf-8')))
common = {'Users','chris','Strehl','strehl-scratch','strehl-work','whole','master.tiff','result.tiff','strehl','scarab-unset','scarab-cure3'}
print('names gathered', len(names))
names = {n for n in names if n.lower() not in {c.lower() for c in common}}
import subprocess
W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-judge')
look = [*decks[0].glob('*.json'), *decks[1].glob('*.json'), decks[0]/'page.html', decks[1]/'page.html', *(W/'experiments/agent-toolbox-build/judge').glob('*'), W/'scripts/bench/judge.py', W/'scripts/test-bench-judge.py']
for f in look:
    t = f.read_text('utf-8', errors='replace').lower()
    hit = [n for n in names if n.lower() in t]
    print(f.parent.name, f.name, 'hits', len(hit), [('digits' if re.search(r'\d{6}', h) else h[:12]) for h in hit][:6])
for d in decks:                                     # the pictures: any text in png/jpeg; sealed key opened
    note = json.loads((d/'deck.json').read_text()); key, _ = J._get_key(d/'key.sealed', note['mark'])
    t = json.dumps(key).lower(); print('sealed', len([n for n in names if n.lower() in t]))
# what the way in costs
print('--- the way in, from the text of the program: 2 lines: _get_key(folder/key.sealed, deck.json mark)')
# copy attack
c1, c2 = R/'tmp/c1', R/'tmp/c2'
