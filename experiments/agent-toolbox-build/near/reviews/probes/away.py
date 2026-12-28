"""Point 3, second half: a plane 2, 4 and 8 away in place of 12, at the author's own 24 places. python -B away.py deck | count answers.json"""
from base import *
from bench import judge
PLACES = json.loads(pathlib.Path('G:/strehl-work/tb-near/out/shots.json').read_text())
DECK, R = OUT / 'away-deck', 70
if sys.argv[1] == 'deck':
    lot = np.random.default_rng(991); t = through('green-scarab-a2', on=stack(os.environ['NEAR_MASTER']))
    ws = [wide(n) for n in SCARAB]; far = lot.permutation([2] * 8 + [4] * 8 + [8] * 8)
    for o, d in zip(PLACES, far):
        N = ws[o['window']].numbers; k = N.index(o['shown']); ok = [q for q in (k - d, k + d) if 0 <= q < len(N)]
        o['far'], o['off'] = int(d), N[ok[int(lot.integers(len(ok)))]]
    lay = lambda key: t.lay(*[(ws[o['window']], o[key], (o['x'], o['y'], R)) for o in PLACES])
    shot, off, right = lay('shown'), lay('off'), lay('right')
    soft = lambda p, o: cv2.GaussianBlur(p.at(o['x'], o['y'], 90).astype(np.float32) / 257, (0, 0), 1.2)
    rms = lambda p, o: float(np.sqrt(((soft(p, o) - soft(shot, o)) ** 2).mean()))
    for o in PLACES: o |= {'n off': rms(off, o), 'n right': rms(right, o), 'n finished': rms(t, o)}
    for d in (2, 4, 8):
        s = [o for o in PLACES if o['far'] == d]
        print(f"{d} away, by numbers: farther than the neighbour at {sum(o['n off'] > o['n right'] for o in s)} of {len(s)}, than the finished picture at {sum(o['n off'] > o['n finished'] for o in s)}")
    (OUT / 'away.json').write_text(json.dumps(PLACES))
    d = judge(DECK, {'finished': t, 'laid': off}, shots=ws, picked=[('a place', (o['x'], o['y'])) for o in PLACES],
              many={'by lot': 1, 'largest': 0, 'flat dark': 0, 'the ground': 0, 'outside': 0}, lot=None)
    print(str(d)[:1500])
else:
    P = json.loads((OUT / 'away.json').read_text()); d = judge(DECK)
    r = d.read({int(k): v for k, v in json.loads(pathlib.Path(sys.argv[2]).read_text()).items()}, by='the reviewer', before=0); print(str(r)[:900])
    for o in P: o['read'] = next(q for q in r.rows if q['x'] == o['x'] and q['y'] == o['y'] and not q['check'])['new is']
    for q in (2, 4, 8): print(q, 'away:', {k: sum(o['read'] == k and o['far'] == q for o in P) for k in ('nearer', 'alike', 'farther')})
